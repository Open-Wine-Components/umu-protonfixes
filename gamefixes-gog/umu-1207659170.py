"""Game fix for Worms Forts: Under Siege

The game crashes the moment it plays its first FMV (an unhandled page fault
in quartz/winegstreamer while decoding the .mpg intro videos). Moving the
videos aside makes the game skip them, like an in-game "skip intro" option.
They are kept next to where they were, so they can be put back.
"""

import glob
import os

from protonfixes import util
from protonfixes.logger import log


def main() -> None:
    """Move the crashing intro videos aside so the game skips them"""
    fmv_dir = os.path.join(util.get_game_install_path(), 'data', 'FMV')
    videos = glob.glob(os.path.join(fmv_dir, '*.mpg'))
    if not videos:
        return

    backup_dir = os.path.join(fmv_dir, 'protonfixes-disabled')
    os.makedirs(backup_dir, exist_ok=True)
    for video in videos:
        os.rename(video, os.path.join(backup_dir, os.path.basename(video)))
    log.info(f'Moved {len(videos)} crashing FMV file(s) to "{backup_dir}"')
