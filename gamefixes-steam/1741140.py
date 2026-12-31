"""Game fix for War Wind"""

import os

from protonfixes import util

# hook=0: Opening the multiplayer and custom scenario wizard from the main menu
# corrupts the colors of the menu, and they stay wrong after it is closed. The
# game runs in 256 colors, and cnc-ddraw hooks the palette functions of Windows,
# which can overwrite the palette of the game with the one of the dialog.
#
# windowed, fullscreen, maintas: Use borderless fullscreen and keep the aspect
# ratio. When cnc-ddraw changes the display mode to 640x480, Wine scales it to
# the screen and takes the last rows of the screen for the desktop. Its cursor is
# shown there and the game stops scrolling.
#
# minfps: From cnc-ddraw's War Wind preset, which is only in its default file.
DDRAW_INI = """\
[WW]
hook=0
windowed=true
fullscreen=true
maintas=true
minfps=-1
"""


def early() -> None:
    """Use the cnc-ddraw that is included in GE-Proton, PROTON_USE_CNC_DDRAW=0 turns it off"""
    if 'PROTON_USE_CNC_DDRAW' not in os.environ:
        util.set_environment('PROTON_USE_CNC_DDRAW', '1')


def main() -> None:
    """Fix the videos, the Windows NT prompt, the menu colors and the scrolling"""
    # The intro crashes with Wine's Cinepak decoder
    util.protontricks('cinepak')

    # Skip the "Operation under Windows NT is not supported" prompt. The
    # win_version setting of cnc-ddraw can't be used, it does not work with hook=0
    key = 'HKEY_CURRENT_USER\\Software\\Wine\\AppDefaults\\WW.EXE'
    if not util.regedit_key_exists(key):
        util.regedit_add(key, 'Version', 'REG_SZ', 'win95')

    # Proton takes an empty value and 0 as off
    if os.environ.get('PROTON_USE_CNC_DDRAW', '') not in ('', '0'):
        configure_cnc_ddraw()


def configure_cnc_ddraw() -> None:
    """Use a separate file next to cnc-ddraw's own ddraw.ini, so that one is not changed"""
    if 'CNC_DDRAW_CONFIG_FILE' in os.environ:
        return

    # Settings that are not in the file use the built-in defaults of cnc-ddraw
    ini = util.protonprefix() / 'drive_c/windows/syswow64/war-wind-ddraw.ini'
    if not ini.exists():
        ini.write_text(DDRAW_INI, encoding='ascii')
    util.set_environment(
        'CNC_DDRAW_CONFIG_FILE', 'C:\\windows\\syswow64\\war-wind-ddraw.ini'
    )