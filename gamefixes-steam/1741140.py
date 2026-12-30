"""Game fix for War Wind"""

import os
import re

from protonfixes import util
from protonfixes.logger import log


def early() -> None:
    """Use the cnc-ddraw that is included in GE-Proton, PROTON_USE_CNC_DDRAW=0 turns it off"""
    if 'PROTON_USE_CNC_DDRAW' not in os.environ:
        util.set_environment('PROTON_USE_CNC_DDRAW', '1')


def main() -> None:
    """Fix the videos, the Windows NT prompt and the colors of the main menu"""
    # The intro crashes with Wine's Cinepak decoder
    util.protontricks('cinepak')

    # Skip the "Operation under Windows NT is not supported" prompt. The
    # win_version setting of cnc-ddraw can't be used, it does not work with hook=0
    key = 'HKEY_CURRENT_USER\\Software\\Wine\\AppDefaults\\WW.EXE'
    if not util.regedit_key_exists(key):
        util.regedit_add(key, 'Version', 'REG_SZ', 'win95')

    disable_cnc_ddraw_hooks()


def disable_cnc_ddraw_hooks() -> None:
    """Set hook=0 for War Wind in cnc-ddraw's ddraw.ini

    Opening the multiplayer and custom scenario wizard from the main menu
    corrupts the colors of the menu, and they stay wrong after it is closed.
    The game runs in 256 colors, and cnc-ddraw hooks the palette functions of
    Windows (SelectPalette, RealizePalette), which can overwrite the palette of
    the game with the one of the dialog. There is no setting for only these
    hooks, so turn all of them off.
    """
    ini = util.protonprefix() / 'drive_c/windows/syswow64/ddraw.ini'

    if not ini.is_file():
        # cnc-ddraw only generates its default file if there is none, and uses
        # its built-in defaults for missing settings. minfps is from its preset.
        log.info('Creating ddraw.ini')
        ini.write_bytes(b'[WW]\r\nhook=0\r\nminfps=-1\r\n')
        return

    # Add it to the War Wind preset, leave everything else as it is
    old = ini.read_bytes()
    new = re.sub(rb'(?m)^\[WW\](\r?\n)(?!hook=)', rb'[WW]\1hook=0\1', old, count=1)
    if new != old:
        log.info('Setting hook=0 for War Wind in ddraw.ini')
        ini.write_bytes(new)