"""Game fix for Zeus + Poseidon"""

import os

from protonfixes import util


def early() -> None:
    """Use the cnc-ddraw that is included in GE-Proton, PROTON_USE_CNC_DDRAW=0 turns it off"""
    # Fixes menu flicker and alt+tab related issues
    if 'PROTON_USE_CNC_DDRAW' not in os.environ:
        util.set_environment('PROTON_USE_CNC_DDRAW', '1')


def main() -> None:
    pass