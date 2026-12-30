"""Game fix for Mafia: Definitive Edition (v1.0.0.1 builds)

The launch-era build dies silently under Proton: it CoCreates a
Media Foundation class ({cf2fe956-b425-4a32-bd24-c142e55d244d},
IID {9471ba93-4183-40bb-89d8-9fb8b5372836}) that Wine does not
implement, its Steamworks signature check fails on Wine's wintrust,
and SteamAPI_Init() then fails without a Steam client
("[S_API FAIL] ... unable to locate a running instance of Steam").
The current Steam build does not need this; v1.0.0.1 does.

Installs small stub DLLs (source + sha256-pinned prebuilts) from
https://github.com/adhimiw/mafia-definitive-edition-linux-fix
plus the historical preconfig steps (seccomp, launcher bypass,
native d3dcompiler_47, videoconfig.cfg). Verified with
GE-Proton10-23 on the v1.0.0.1 build.
"""

import hashlib
import shutil
import subprocess
import urllib.request

from protonfixes import util
from protonfixes.logger import log

_BASE_URL = (
    'https://raw.githubusercontent.com/adhimiw/'
    'mafia-definitive-edition-linux-fix/main/dlls'
)
_DLLS = {
    'mftrans_stub.dll':
        'e7228caa8b7f7e8d6c46c887bc335f7bda952cebd79d5ac7f5f2617f819f8875',
    'wintrust.dll':
        '7b9b7dd7e10d65328a504957fffb28cec29c559b95cff61c4c82aa192213d5f3',
    'steamclient_proxy.dll':
        'e8c59c0796d78997e703f83700fa234545e6aa688fa0882ba21c6a969d03ae4e',
}

_REG = r"""Windows Registry Editor Version 5.00

[HKEY_LOCAL_MACHINE\Software\Classes\CLSID\{cf2fe956-b425-4a32-bd24-c142e55d244d}]
@="MF Transcode Policy Set Stub"

[HKEY_LOCAL_MACHINE\Software\Classes\CLSID\{cf2fe956-b425-4a32-bd24-c142e55d244d}\InprocServer32]
@="C:\\windows\\system32\\mftrans_stub.dll"
"ThreadingModel"="Both"

[HKEY_CURRENT_USER\Software\Valve\Steam\ActiveProcess]
"SteamClientDll64"="C:\\Program Files (x86)\\Steam\\steamclient_proxy.dll"

[HKEY_CURRENT_USER\Software\Wine\DllOverrides]
"wintrust"="native"
"*d3dcompiler_47"="native"
"""


def _download(name: str, sha256: str):
    """Download a pinned stub DLL into the prefix temp dir."""
    cache = util.protonprefix() / 'drive_c' / 'windows' / 'temp' / 'mafiafix'
    cache.mkdir(parents=True, exist_ok=True)
    dest = cache / name
    if dest.is_file() and hashlib.sha256(dest.read_bytes()).hexdigest() == sha256:
        return dest
    log.info(f'Downloading {name}')
    urllib.request.urlretrieve(f'{_BASE_URL}/{name}', dest)
    if hashlib.sha256(dest.read_bytes()).hexdigest() != sha256:
        raise RuntimeError(f'sha256 mismatch for {name}')
    return dest


def main() -> None:
    util.set_environment('PROTON_USE_SECCOMP', '1')
    util.replace_command('launcher.exe', 'mafiadefinitiveedition.exe')
    util.protontricks('d3dcompiler_47')

    prefix = util.protonprefix()
    system32 = prefix / 'drive_c' / 'windows' / 'system32'
    steamdir = prefix / 'drive_c' / 'Program Files (x86)' / 'Steam'
    steamdir.mkdir(parents=True, exist_ok=True)

    shutil.copy2(_download('mftrans_stub.dll', _DLLS['mftrans_stub.dll']),
                 system32 / 'mftrans_stub.dll')

    wintrust = system32 / 'wintrust.dll'
    if wintrust.exists() or wintrust.is_symlink():
        wintrust.unlink()
    shutil.copy2(_download('wintrust.dll', _DLLS['wintrust.dll']), wintrust)

    shutil.copy2(
        _download('steamclient_proxy.dll', _DLLS['steamclient_proxy.dll']),
        steamdir / 'steamclient_proxy.dll',
    )

    # Registry: MF stub class, fake Steam client, dll overrides.
    # Written as a .reg file because the CLSID InprocServer32 entry
    # is a default value, which regedit_add() cannot express.
    regfile = prefix / 'drive_c' / 'mafiafix.reg'
    regfile.write_text(_REG, encoding='ascii')
    env = dict(util.protonmain.g_session.env)
    env['WINEPREFIX'] = str(prefix)
    env['WINE'] = util.protonmain.g_proton.wine_bin
    env['WINELOADER'] = util.protonmain.g_proton.wine_bin
    env['WINESERVER'] = util.protonmain.g_proton.wineserver_bin
    subprocess.call(['wine', 'regedit', '/S', r'C:\mafiafix.reg'], env=env)
    regfile.unlink(missing_ok=True)

    util.winedll_override('wintrust', util.OverrideOrder.NATIVE)

    # Pre-create the video config the historical fix provided.
    saves = (
        prefix / 'drive_c' / 'users' / 'steamuser' / 'My Documents'
        / 'My Games' / 'Mafia Definitive Edition' / 'Saves'
    )
    saves.mkdir(parents=True, exist_ok=True)
    videoconfig = saves / 'videoconfig.cfg'
    if not videoconfig.exists():
        videoconfig.write_text('-6 0 1920 1080 0 0 0 0 0')
