"""Atomfall
Make AMD AGS visible to the game executable, so HDR can be enabled on AMD GPUs.

The game runs bin\\Atomfall_dx12.exe, but ships amd_ags_x64.dll in the game
root. Before loading AGS it checks the DLL's version (it must be 6.0.1), and
on Windows it finds the copy that AMD's driver installs into System32. Under
Proton nothing is found next to the executable, so AGS is never initialised
and the HDR option stays greyed out. Link the shipped DLL into bin\\.
Needs the kernelbase version-info patch (PR #1088), which makes the version
query report the shipped DLL instead of Proton's builtin amd_ags_x64.
"""

import os
from protonfixes import util
from protonfixes.logger import log


def find_file(directory: str, name: str) -> str:
    """Return the path of name in directory, matched case-insensitively, or ''"""
    try:
        for entry in os.listdir(directory):
            if entry.lower() == name:
                return os.path.join(directory, entry)
    except OSError:
        pass
    return ''


def main() -> None:
    game_dir = util.get_game_install_path()
    bin_dir = find_file(game_dir, 'bin')
    ags = find_file(game_dir, 'amd_ags_x64.dll')
    if not bin_dir or not ags or find_file(bin_dir, 'amd_ags_x64.dll'):
        return

    try:
        os.symlink(os.path.join('..', os.path.basename(ags)), os.path.join(bin_dir, 'amd_ags_x64.dll'))
        log.info('Linked amd_ags_x64.dll into bin for HDR')
    except OSError as e:
        log.warn(f'Could not link amd_ags_x64.dll into bin: {e}')
