"""Game fix for Warframe
Will not launch without SteamDeck=0
Hide Wine exports to allow DX11 flip-model and HDR detection.
Don't deactivate it on Wayland when the host keyboard focus leaves its window.
"""

from protonfixes import util


def main() -> None:
    util.set_environment('SteamDeck', '0')
    # The DX11 renderer skips flip-model and IDXGIOutput6 HDR detection when
    # wine_get_version is available, even with Optimized Flip-Model enabled.
    util.protontricks('hidewineexports=enable')
    # In fullscreen the game minimizes itself when it loses focus. With
    # Wine-Wayland on GNOME, restoring it from Alt+Tab, the dock or the overview
    # ends in another focus loss, and it minimizes itself again. Only the
    # Wayland driver reads this variable.
    util.set_environment('WAYLANDDRV_FOCUS_LOSS', '0')
