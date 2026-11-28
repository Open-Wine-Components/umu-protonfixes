"""Company Of Heroes 2"""

import sys

from protonfixes import util


def main() -> None:
    # Needed to fix multiplayer desync
    util.protontricks('ucrtbase2019')

    # The game stays on its splash screen with an invisible main menu at
    # refresh rates above 120 Hz (seen at 144, 180 and 240 Hz). This also
    # happens on Windows, where Relic's support suggests -refresh 120.
    # DXGI picks the display mode with the closest refresh rate, so monitors
    # below 120 Hz keep their own rate. Keep a -refresh the user set
    # themselves.
    if not any(arg.lower() == '-refresh' for arg in sys.argv):
        util.append_argument('-refresh')
        util.append_argument('120')
