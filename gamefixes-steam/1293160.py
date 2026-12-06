"""Game fix for The Medium"""

import re
import struct
from pathlib import Path

from protonfixes import util
from protonfixes.logger import log

# The game saves the chosen audio output as a Wwise device ID (FNV-1 hash of
# the endpoint ID string) in PlayerProfile.sav and applies it whenever user
# settings are applied (main menu, New Game, Continue). Wine gives audio
# endpoints new random GUIDs in every prefix, so a profile restored from Steam
# Cloud or an older prefix names a device that does not exist. Wwise then
# drops its output and waits for that device forever: no sound after the
# title screen, including the opening cinematic. Picking a device in the
# settings menu restores sound only until the next New Game, because the game
# does not write the choice back to the profile. -1 means "default device".

DEFAULT_DEVICE = -1
RENDER_KEY = re.compile(
    r'^\[Software\\\\Microsoft\\\\Windows\\\\CurrentVersion\\\\MMDevices'
    r'\\\\Audio\\\\Render\\\\(\{[0-9A-Fa-f-]{36}\})\]'
)
STATE_VALUE = re.compile(r'^"DeviceState"=dword:([0-9a-fA-F]{8})')


def wwise_device_id(endpoint_guid: str) -> int:
    """AK::GetDeviceID(): FNV-1 32-bit of the lowercased endpoint ID string."""
    value = 0x811C9DC5
    for byte in f'{{0.0.0.00000000}}.{endpoint_guid}'.lower().encode():
        value = (value * 0x01000193) & 0xFFFFFFFF
        value ^= byte
    return value


def active_device_ids(system_reg: Path) -> set[int]:
    """Wwise IDs of the active render endpoints in the prefix registry."""
    ids: set[int] = set()
    guid = None
    with system_reg.open(encoding='utf-8', errors='replace') as reg:
        for line in reg:
            if line.startswith('['):
                match = RENDER_KEY.match(line)
                guid = match.group(1) if match else None
            elif guid:
                match = STATE_VALUE.match(line)
                if match and int(match.group(1), 16) & 1:
                    ids.add(wwise_device_id(guid))
    return ids


def audio_device_offset(data: bytes | bytearray) -> int | None:
    """Offset of the AudioDeviceUID Int64Property value, or None."""
    name = b'AudioDeviceUID\x00'
    pos = data.find(name)
    if pos < 0:
        return None
    pos += len(name)
    (type_len,) = struct.unpack_from('<i', data, pos)
    if data[pos + 4 : pos + 4 + type_len] != b'Int64Property\x00':
        return None
    pos += 4 + type_len
    size, index = struct.unpack_from('<ii', data, pos)
    if size != 8 or index != 0 or data[pos + 8] != 0:
        return None
    return pos + 9


def main() -> None:
    prefix = util.protonprefix()
    saves = prefix / 'drive_c/users/steamuser/AppData/Local/Medium/Saved/SaveGames'
    system_reg = prefix / 'system.reg'
    profiles = list(saves.glob('*/PlayerProfile.sav'))
    if not profiles or not system_reg.is_file():
        return

    try:
        devices = active_device_ids(system_reg)
    except OSError as e:
        log.warn(f'Could not read the audio endpoints from {system_reg}: {e}')
        return

    for profile in profiles:
        try:
            data = bytearray(profile.read_bytes())
            offset = audio_device_offset(data)
            if offset is None:
                continue
            (device,) = struct.unpack_from('<q', data, offset)
            if device == DEFAULT_DEVICE or (device & 0xFFFFFFFF) in devices:
                continue
            struct.pack_into('<q', data, offset, DEFAULT_DEVICE)
            profile.write_bytes(data)
            log.info(
                f'Reset the saved audio output {device & 0xFFFFFFFF:#010x} '
                'to the default device; no such device in this prefix'
            )
        except (OSError, struct.error) as e:
            log.warn(f'Could not check the audio output in {profile}: {e}')
