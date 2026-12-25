"""For Lara Croft GO (specific to GOG version)"""

from protonfixes import util


def main() -> None:
    """Copy of steam_api64 shipped with the game is too old to support all functions the game uses. Not sure how this
    works on Windows
    """
    util.winedll_override('steam_api64', util.OverrideOrder.DISABLED)
