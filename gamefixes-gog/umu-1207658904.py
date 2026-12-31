"""Dark Reign + Expansion"""

from protonfixes import util


def main() -> None:
    """Use the bundled DirectDraw DLL and disable D7VK to prevent a startup crash."""
    util.winedll_override('ddraw', util.OverrideOrder.NATIVE_BUILTIN)
    util.set_environment('PROTON_NO_D7VK', '1')
