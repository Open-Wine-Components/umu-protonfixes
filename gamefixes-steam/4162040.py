"""Game fix for Zenless Zone Zero"""

from protonfixes import util


def main() -> None:
    """The launcher is offset under Proton unless Vulkan OPWR is disabled"""
    util.set_environment('WINE_DISABLE_VULKAN_OPWR', '1')
