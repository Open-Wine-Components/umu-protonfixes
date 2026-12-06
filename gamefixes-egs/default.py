"""Setup for all EGS games (EGL will do this normally)"""

from protonfixes import util


def main() -> None:
    util.protontricks('vcrun2022')
    # Skip the Wine start of `reg add` once the key is there (#699)
    if not util.regedit_key_exists('HKCR\\com.epicgames.launcher'):
        util.regedit_add('HKCR\\com.epicgames.launcher')
