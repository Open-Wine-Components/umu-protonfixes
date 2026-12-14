"""Game fix for VRChat."""

import os
from contextlib import suppress
from pathlib import Path

from protonfixes import util
from protonfixes.logger import log


# VRChat resolves video player links with the yt-dlp build it ships. That build
# asks YouTube through two fixed clients, which at the moment return no address
# that can be played, so YouTube links fail in every video player.
#
# This fix installs a yt-dlp plugin into the prefix. VRChat's yt-dlp itself is
# not replaced or changed. The plugin only acts when the tool's own YouTube
# clients return no format with video and audio together: it then asks once
# more through the visionos client and offers that client's HLS manifest, which
# Proton's Media Foundation plays with audio. The visionos client has no single
# format with both; left to itself, VRChat's format selection takes one of its
# video-only formats and the video plays without sound. A result of the tool's
# own clients that has video and audio in one format is passed on unchanged.
#
# PROTON_VRCHAT_YOUTUBE_FALLBACK=0 removes the plugin, to see what VRChat's own
# tool does without it.
FALLBACK_VARIABLE = 'PROTON_VRCHAT_YOUTUBE_FALLBACK'

PLUGIN_SOURCE = '''"""YouTube fallback for the yt-dlp shipped with VRChat."""

from yt_dlp.extractor.youtube import YoutubeIE
from yt_dlp.extractor.youtube._base import INNERTUBE_CLIENTS


FALLBACK_CLIENT = "visionos"


def _has_merged_format(info):
    # The test yt-dlp's format selection uses: video and audio in one format.
    return any(
        "none" not in (format_info.get("vcodec"), format_info.get("acodec"))
        for format_info in (info or {}).get("formats") or []
    )


def _hls_manifest(info):
    for format_info in (info or {}).get("formats") or []:
        protocol = format_info.get("protocol") or ""
        if protocol.startswith("m3u8") and format_info.get("manifest_url"):
            return format_info["manifest_url"]
    return None


_original_real_extract = YoutubeIE._real_extract


def _extract_with_fallback_client(extractor, url):
    if FALLBACK_CLIENT not in INNERTUBE_CLIENTS:
        return None

    youtube_args = extractor._downloader.params.setdefault(
        "extractor_args", {}).setdefault("youtube", {})
    saved_clients = youtube_args.get("player_client")
    youtube_args["player_client"] = [FALLBACK_CLIENT]
    try:
        return _original_real_extract(extractor, url)
    except Exception:
        return None
    finally:
        if saved_clients is None:
            youtube_args.pop("player_client", None)
        else:
            youtube_args["player_client"] = saved_clients


if not getattr(_original_real_extract, "_ge_proton_vrchat_fallback", False):
    def _real_extract_with_fallback(self, url):
        error = None
        try:
            info = _original_real_extract(self, url)
        except Exception as extract_error:
            info, error = None, extract_error

        if not _has_merged_format(info):
            # Nothing with video and audio together from the build's own
            # clients: ask once more through the fallback client.
            fallback = _extract_with_fallback_client(self, url)
            if _has_merged_format(fallback):
                return fallback

            manifest = _hls_manifest(fallback)
            if manifest:
                # The variants of the manifest carry their audio as a separate
                # rendition, so none of them is a format with audio. The
                # manifest as a whole has both.
                #
                # The address is only printed for the game, never downloaded
                # by this tool. "https" as its protocol lets it pass the
                # format selection of VRChat's Unity video player as well,
                # which asks for [protocol^=http]; the AVPro player's
                # selection has no such condition.
                fallback["formats"] = [{
                    "format_id": "ge-proton-hls",
                    "format_note": "HLS manifest",
                    "url": manifest,
                    "manifest_url": manifest,
                    "protocol": "https",
                    "ext": "mp4",
                    "vcodec": "avc1",
                    "acodec": "mp4a.40.2",
                }]
                return fallback

        # The build's own result, or its own error, unchanged.
        if info is None:
            raise error
        return info

    _real_extract_with_fallback._ge_proton_vrchat_fallback = True
    YoutubeIE._real_extract = _real_extract_with_fallback
'''


def _install_plugin(plugin_path: Path) -> None:
    log.info(
        "VRChat's yt-dlp runs with the YouTube fallback plugin "
        f'({FALLBACK_VARIABLE}=0 removes it)'
    )
    source = PLUGIN_SOURCE.encode('utf-8')
    plugin_path.parent.mkdir(parents=True, exist_ok=True)
    if not plugin_path.is_file() or plugin_path.read_bytes() != source:
        plugin_path.write_bytes(source)


def _remove_plugin(plugin_dir: Path, plugin_path: Path) -> None:
    cache_dir = plugin_path.parent / '__pycache__'
    for stale in (plugin_path, *cache_dir.glob(f'{plugin_path.stem}.*.pyc')):
        if stale.is_file() or stale.is_symlink():
            stale.unlink()
            log.info(
                f"{FALLBACK_VARIABLE}=0: removed yt-dlp plugin file '{stale}', "
                "VRChat's yt-dlp runs unmodified"
            )

    # The directories this fix created, up to "yt-dlp" in the user's application
    # data. One that holds anything else is kept.
    yt_dlp_dir = plugin_dir.parent.parent
    for directory in (cache_dir, *plugin_path.parents):
        with suppress(OSError):
            directory.rmdir()
        if directory == yt_dlp_dir:
            break


def main() -> None:
    """Install the YouTube fallback plugin, or remove it from the prefix."""
    plugin_dir = (
        util.protonprefix()
        / 'drive_c/users/steamuser/AppData/Roaming/yt-dlp/plugins'
        / 'ge-proton-vrchat'
    )
    plugin_path = plugin_dir / 'yt_dlp_plugins/extractor/vrchat_visionos.py'

    try:
        if os.environ.get(FALLBACK_VARIABLE, '') == '0':
            _remove_plugin(plugin_dir, plugin_path)
        else:
            _install_plugin(plugin_path)
    except OSError as error:
        log.warn(
            f"Failed to update VRChat yt-dlp plugin at '{plugin_path}': "
            f'{error}'
        )
