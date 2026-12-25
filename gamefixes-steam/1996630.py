"""Game fix for Dungeon Keeper Gold

Runs KeeperFX (https://keeperfx.net), an open-source remake of the game that
does not need DOSBox. It includes the levels of The Deeper Dungeons, in the
menu under "Free Play Levels".

KeeperFX is installed on the first launch, into the folder "keeperfx" inside
the game's folder. The original game is not changed. If the installation
fails, the original game starts in DOSBox.

PROTON_USE_KEEPERFX=0 starts the original game in DOSBox.
"""

import hashlib
import os
import platform
import shutil
import subprocess
import sys
import tarfile
import urllib.request

from pathlib import Path

from protonfixes import util
from protonfixes.logger import log

SWITCH = 'PROTON_USE_KEEPERFX'

KEEPERFX_VERSION = '1.4.0'
KEEPERFX_URL = 'https://github.com/dkfans/keeperfx/releases/download/v1.4.0/keeperfx_1_4_0_complete.7z'
KEEPERFX_SHA256 = '82d9d5634e8ea6cabb8f62fbd4830b758919893863cd313517af256a3040a279'

# KeeperFX is only released as a 7z archive, which neither Python nor the Steam
# runtime can unpack
SEVENZIP_URL = 'https://github.com/ip7z/7zip/releases/download/26.06/'
SEVENZIP = {
    'x86_64': (
        '7z2606-linux-x64.tar.xz',
        '2b539cf067b2ad48e1baa5093dbaa8818b73542d1222a0ffde9dc5f2922ea62e',
    ),
    'aarch64': (
        '7z2606-linux-arm64.tar.xz',
        'edcc408aacce77da5223728f2eceb5e9f6dc713b8a9df934ad21e2a7f7560627',
    ),
}

# Files that KeeperFX needs from the original game, see
# docs/files_required_from_original_dk.txt in its repository
REQUIRED_FILES = (
    'data/bluepal.dat',
    'data/bluepall.dat',
    'data/dogpal.pal',
    'data/hitpall.dat',
    'data/lightng.pal',
    'data/main.pal',
    'data/mapfadeg.dat',
    'data/redpal.col',
    'data/redpall.dat',
    'data/slab0-0.dat',
    'data/slab0-1.dat',
    'data/vampal.pal',
    'data/whitepal.col',
    'sound/atmos1.sbk',
    'sound/atmos2.sbk',
    'sound/bullfrog.sbk',
)
MUSIC_FILES = tuple(f'keeper{track:02}.ogg' for track in range(2, 8))

# Free space for the archive and the unpacked files
REQUIRED_SPACE = 1200 * 1024 * 1024


def _find_file(base: Path, name: str) -> Path | None:
    """Find a file below base, ignoring the case of its path"""
    current = base
    for part in name.split('/'):
        try:
            matches = [x for x in current.iterdir() if x.name.lower() == part]
        except OSError:
            return None
        if not matches:
            return None
        current = matches[0]
    return current


def _find_game_dir(exe: Path) -> Path | None:
    """Find the folder with the files of the original game"""
    candidates = [*exe.parents][:3]
    candidates += [Path(util.get_game_install_path()), Path.cwd()]
    for path in candidates:
        if all(_find_file(path, name) for name in REQUIRED_FILES):
            return path
    return None


def _download(url: str, sha256: str, target: Path) -> None:
    log.info(f'Downloading {url}')
    hasher = hashlib.sha256()
    with urllib.request.urlopen(url, timeout=30) as resp, target.open('wb') as file:
        while chunk := resp.read(1024 * 1024):
            file.write(chunk)
            hasher.update(chunk)
    if hasher.hexdigest() != sha256:
        raise ValueError(f'Checksum of {target.name} does not match')


def _install(game_dir: Path, target: Path) -> None:
    """Install KeeperFX, target only appears once it is complete"""
    if shutil.disk_usage(game_dir).free < REQUIRED_SPACE:
        raise OSError('Not enough free disk space, 1.2 GB are needed')

    temp = game_dir / '.keeperfx-install'
    shutil.rmtree(temp, ignore_errors=True)
    new = temp / 'keeperfx'
    new.mkdir(parents=True)
    try:
        name, sha256 = SEVENZIP[platform.machine()]
        _download(SEVENZIP_URL + name, sha256, temp / name)
        with tarfile.open(temp / name) as tar:
            tar.extract('7zzs', temp, filter='data')

        archive = temp / 'keeperfx.7z'
        _download(KEEPERFX_URL, KEEPERFX_SHA256, archive)
        log.info(f'Unpacking KeeperFX {KEEPERFX_VERSION}')
        subprocess.run(
            [temp / '7zzs', 'x', '-y', f'-o{new}', archive],
            check=True,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
        )

        for name in REQUIRED_FILES:
            source = _find_file(game_dir, name)
            if not source:
                raise FileNotFoundError(f'{name} is missing in "{game_dir}"')
            dest = new / name
            dest.parent.mkdir(exist_ok=True)
            shutil.copyfile(source, dest)
        (new / 'music').mkdir(exist_ok=True)
        for name in MUSIC_FILES:
            if source := _find_file(game_dir, name):
                shutil.copyfile(source, new / 'music' / name)

        new.rename(target)
    finally:
        shutil.rmtree(temp, ignore_errors=True)
    log.info(f'Installed KeeperFX {KEEPERFX_VERSION} to "{target}"')


def main() -> None:
    """Install KeeperFX and start it instead of DOSBox"""
    if os.environ.get(SWITCH) == '0':
        log.info(f'{SWITCH}=0: starting the original game')
        return

    # Steam starts "DOSBOX\Dungeon Keeper.exe", GOG starts DOSBox itself.
    # Leave everything else alone, e.g. tools started in the prefix.
    exe = Path(sys.argv[2])
    if not exe.name.lower().startswith(('dosbox', 'dungeon keeper')):
        return

    game_dir = _find_game_dir(exe)
    if not game_dir:
        log.warn('Files of the original game not found, not using KeeperFX')
        return

    target = game_dir / 'keeperfx'
    keeperfx = target / 'keeperfx.exe'
    if not keeperfx.is_file():
        try:
            _install(game_dir, target)
        except (KeyError, OSError, ValueError, tarfile.TarError) as error:
            log.warn(f'Failed to install KeeperFX, using DOSBox: {error!r}')
            return
        except subprocess.CalledProcessError as error:
            log.warn(f'Failed to unpack KeeperFX, using DOSBox: {error!r}')
            return

    log.info(f'Starting KeeperFX, {SWITCH}=0 starts the original game')
    # The arguments are meant for DOSBox
    sys.argv[2:] = [str(keeperfx)]
    os.chdir(target)
