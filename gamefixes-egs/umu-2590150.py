"""Install the EOS redistributable for Faaast Penguin on Epic Games Store."""

from protonfixes import util


def main() -> None:
    eos_service = (
        util.protonprefix()
        / 'drive_c/Program Files (x86)/Epic Games/Epic Online Services/service'
        / 'EpicOnlineServicesHost.exe'
    )
    if not eos_service.is_file():
        util.protontricks('eossdk')
