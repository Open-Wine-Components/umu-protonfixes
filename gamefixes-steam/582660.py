"""Game fix for Black Desert Online"""

import os
import shutil
import urllib.request

from protonfixes import util
from protonfixes.logger import log

# Where the launcher updates its own files from (NA/EU service)
PASUPPORT_URL = 'https://naeu-o-dn.playblackdesert.com/UploadData/PASupport.dll'


def main() -> None:
    """Black Desert Online add NOSTEAM option."""
    # Fixes the startup process.
    if 'NOSTEAM' in os.environ:
        util.replace_command('--steam', '')
        install_pasupport()
    else:
        # Only the Pearl Abyss login wants it, keep a copy that a NOSTEAM run
        # left in the game folder out of the Steam login
        util.winedll_override('PASupport', util.OverrideOrder.DISABLED)
    # Needed for Launcher
    util.set_environment('WINE_DISABLE_KERNEL_WRITEWATCH', '1')
    configpath = os.path.join(
        util.protonprefix(),
        'drive_c/users/steamuser/My Documents/Black Desert',
    )
    if not os.path.exists(configpath):
        os.makedirs(configpath)
    configgame = os.path.join(configpath, 'GameOptionLauncher.txt')
    if not os.path.isfile(configgame):
        with open(configgame, 'w+', encoding='utf-8') as f:
            f.write('launcherGpu = 0\nlauncherOffScreen = 0')


def install_pasupport() -> None:
    """Get the launcher's PASupport.dll, which the Steam depot does not have

    After a Pearl Abyss login the launcher loads it to register the kept login
    for this machine. Without it the launcher logs 'PASupport.dll load failed'
    and 'Save login information' and 'Auto-login' are forgotten at the next
    start. The launcher's own updater does not fetch it, because the file list
    of the depot already matches the one on the server.
    """
    dll = os.path.join(util.get_game_install_path(), 'PASupport.dll')
    if os.path.isfile(dll):
        return

    tmp = f'{dll}.download'
    try:
        log.info(f'Downloading "{PASUPPORT_URL}" to "{dll}"')
        with (
            urllib.request.urlopen(PASUPPORT_URL, timeout=15) as response,
            open(tmp, 'wb') as f,
        ):
            shutil.copyfileobj(response, f)
        with open(tmp, 'rb') as f:
            if f.read(2) != b'MZ':
                raise ValueError('the server did not send a DLL')
        os.replace(tmp, dll)
    except (OSError, ValueError) as e:
        # Not fatal, the launcher only asks for the login again
        log.warn(f'PASupport.dll is missing, the launcher will not keep the login: {e}')
        if os.path.isfile(tmp):
            os.remove(tmp)
