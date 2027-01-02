"""Dark Reign + Expansion"""

from protonfixes import util


def early() -> None:
    """Use the ddraw.dll that comes with the game, not D7VK

    GOG's dkreign.exe has fixed addresses inside that DLL in place of 14 Windows
    functions, so it crashes at 0x18002077 with any other ddraw.dll.
    """
    # Has to be set before Proton reads its options, main() is too late
    util.set_environment('PROTON_NO_D7VK', '1')


def main() -> None:
    """Load the DLL from the game's folder"""
    util.winedll_override('ddraw', util.OverrideOrder.NATIVE_BUILTIN)
