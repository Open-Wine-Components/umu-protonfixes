"""Game fix for Sonic CD"""

from protonfixes import util


def main() -> None:
    """Installs d3dcompiler_43, d3dx9_43, mdx."""
    util.protontricks('d3dcompiler_43')
    util.protontricks('d3dx9_43')
    util.protontricks('mdx')
