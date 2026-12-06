"""Game fix for The Elder Scrolls Online"""

from protonfixes import util


def main() -> None:
    """Fixes black screen with no sound on launch"""
    util.protontricks('d3dcompiler_47')
