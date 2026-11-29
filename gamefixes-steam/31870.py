"""Nancy Drew Dossier: Lights, Camera, Curses!"""

from protonfixes import util


def main() -> None:
    """Crashes at startup in Ndui.dll without Microsoft's core fonts"""
    util.protontricks('corefonts')
