"""Game fix for The Witcher 3: Wild Hunt

The 5.0 update looks up wine_get_version. When it finds it, the game never
initializes Streamline (DLSS SR/RR, DLSS-G, Reflex) and turns off ray tracing,
path tracing and FSR frame generation. Hide the Wine exports so it takes the
same path as on Windows.

AMD's FSR 4 frame generation provider (amdxcffx64.dll, driver 26.10.1) only
sets up ML frame generation when RtlGetVersion reports Windows 11; with
Proton's default Windows 10 it falls back to its other frame generation path.
Report Windows 11 to witcher3.exe only (#1103).
"""

from protonfixes import util


def _win11_set() -> bool:
    """Check user.reg directly, so the key isn't rewritten with Wine every launch"""
    header = '[software\\\\wine\\\\appdefaults\\\\witcher3.exe]'
    try:
        with open(util.protonprefix() / 'user.reg', encoding='utf-8', errors='replace') as f:
            in_key = False
            for line in f:
                if line.startswith('['):
                    in_key = line.lower().startswith(header)
                elif in_key and line.strip().lower() == '"version"="win11"':
                    return True
    except OSError:
        pass
    return False


def main() -> None:
    util.protontricks('hidewineexports=enable')
    if not _win11_set():
        util.regedit_add('HKCU\\Software\\Wine\\AppDefaults\\witcher3.exe', 'Version', 'REG_SZ', 'win11')
