"""Game fix for Worms 2

GOG's GOGLauncher.exe plays the intro movies through ShellExecute before it
hands off to the game's menu, frontend.exe. Nothing handles .wmv files under
Wine, so that call never resolves and the launch hangs forever: no window, no
error, 0% CPU. frontend.exe is a DirectDraw game that Wine's ddraw can't
display on its own, so it also needs cnc-ddraw.
"""

import sys

from protonfixes import util


def main() -> None:
    """Start frontend.exe directly instead of the hanging GOG launcher, render through cnc-ddraw"""
    if util.replace_command(r'GOGLauncher\.exe', 'frontend.exe'):
        # The launcher's own argument means nothing to frontend.exe
        sys.argv[:] = [arg for arg in sys.argv if arg != 'GOGWORMS2']
    util.protontricks('cnc_ddraw')
