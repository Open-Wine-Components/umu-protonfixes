"""Gets the game id and applies a fix if found"""

import os
import re
import stat
import sys
import csv

from functools import lru_cache
from importlib import import_module
from pathlib import Path

from .util import ProtonVersion
from .config import config, get_localfixes_dir
from .checks import run_checks
from .logger import log


@lru_cache
def get_game_id() -> str:
    """Trys to return the game id from environment variables"""
    if 'UMU_ID' in os.environ:
        return os.environ['UMU_ID']
    if 'SteamAppId' in os.environ:
        return os.environ['SteamAppId']
    if 'SteamGameId' in os.environ:
        return os.environ['SteamGameId']
    if 'STEAM_COMPAT_DATA_PATH' in os.environ:
        return re.findall(r'\d+', os.environ['STEAM_COMPAT_DATA_PATH'])[-1]
    if (store := os.environ.get('STORE')) and (codename := os.environ.get('CODENAME')):
        if resolved := resolve_codename(codename, store):
            return resolved

    log.crit('Game ID not found in environment variables')
    exit()


@lru_cache
def resolve_codename(codename: str, store: str) -> str | None:
    """Resolve a store-internal codename (e.g. Epic AppName, GOG ID) to umu's ID using `umu-database.csv`"""
    db = Path(__file__).parent / 'umu-database.csv'
    with db.open(newline='') as csvfile:
        db_reader = csv.reader(csvfile)
        for row in db_reader:
            if row[2] == codename and row[1] == store:
                return row[3]
    return None


def get_game_title(database: str) -> str:
    """Get the game name from the local umu database"""
    umu_id = os.environ['UMU_ID']
    store = os.environ.get('STORE') or 'none'
    title = 'UNKNOWN'

    try:
        with open(database, newline='', encoding='utf-8') as csvfile:
            csvreader = csv.reader(csvfile)
            for row in csvreader:
                # Check if the row has enough columns and matches both UMU_ID and STORE
                if len(row) > 3 and row[3] == umu_id and row[1] == store:
                    return row[0]
    except FileNotFoundError:
        log.warn(f'CSV file not found: {database}')
    except Exception as ex:
        log.debug(f'Error reading CSV file: {ex}')

    log.warn('Game title not found in CSV')

    return title


@lru_cache
def get_game_name() -> str:
    """Tries to return the game name from environment variables"""
    if os.environ.get('UMU_ID'):
        database = f'{os.path.dirname(os.path.abspath(__file__))}/umu-database.csv'
        return get_game_title(database)

    try:
        log.debug('UMU_ID is not in environment')
        game_library = re.findall(r'.*/steamapps', os.environ['PWD'], re.IGNORECASE)[-1]
        game_manifest = os.path.join(game_library, f'appmanifest_{get_game_id()}.acf')

        with open(game_manifest, encoding='utf-8') as appmanifest:
            for xline in appmanifest.readlines():
                if 'name' in xline.strip():
                    name = re.findall(r'"[^"]+"', xline, re.UNICODE)[-1]
                    return name
    except (OSError, IndexError, UnicodeDecodeError):
        pass

    return 'UNKNOWN'


def get_store_name(store: str) -> str | None:
    """Mapping for store identifier to store name"""
    return {
        'amazon': 'Amazon',
        'battlenet': 'Battle.net',
        'ea': 'EA',
        'egs': 'EGS',
        'gog': 'GOG',
        'humble': 'Humble',
        'itchio': 'Itch.io',
        'steam': 'Steam',
        'ubisoft': 'Ubisoft',
        'zoomplatform': 'ZOOM Platform',
    }.get(store, None)


def get_module_name(game_id: str, default: bool = False, local: bool = False) -> str:
    """Creates the name of a gamefix module, which can be imported"""
    store = 'umu'
    if game_id.isnumeric():
        store = 'steam'
    elif os.environ.get('STORE'):
        store = os.environ.get('STORE', '').lower()

    if store != 'steam':
        log.info(f'Non-steam game {get_game_name()} ({game_id})')

        store_name = get_store_name(store)
        if store_name:
            log.info(f'{store_name} store specified, using {store_name} database')
        else:
            log.info('No store specified, using UMU database')
            store = 'umu'

    return (f'protonfixes.gamefixes-{store}.' if not local else 'localfixes.') + (
        game_id if not default else 'default'
    )


def _is_dir_owned_and_private(path: str | Path) -> bool:
    """Ensure a directory is owned by the current user and not writable by others"""
    try:
        dir_stat = os.stat(path)
    except OSError:
        return False
    return dir_stat.st_uid == os.getuid() and not (
        dir_stat.st_mode & (stat.S_IWGRP | stat.S_IWOTH)
    )


def _run_fix_local(game_id: str, stage: str, default: bool = False) -> bool:
    """Check if a local gamefix is available first and run it"""
    localpath = get_localfixes_dir()
    config_dir = localpath.parent
    module_name = game_id if not default else 'default'

    # Refuse to load local gamefixes from a directory that could be tampered
    # with by other users, to avoid executing attacker-planted code
    if not localpath.is_dir() or not _is_dir_owned_and_private(localpath):
        return False

    # Check if local gamefix exists
    if not (localpath / f'{module_name}.py').is_file():
        return False

    # Ensure local gamefixes are importable as modules via PATH
    with open(localpath / '__init__.py', 'a', encoding='utf-8'):
        config_dir_str = str(config_dir)
        if config_dir_str not in sys.path:
            sys.path.append(config_dir_str)

    # Run fix
    return _run_fix(game_id, stage, default, True)


def _run_fix(
    game_id: str, stage: str, default: bool = False, local: bool = False
) -> bool:
    """Private function, which actually executes gamefixes"""
    fix_type = 'protonfix' if not default else 'defaults'
    scope = 'global' if not local else 'local'

    try:
        module_name = get_module_name(game_id, default, local)
        game_module = import_module(module_name)

        log.info(
            f'Using {stage} stage {scope} {fix_type} for {get_game_name()} ({game_id})'
        )
        if stage == 'early':
            if hasattr(game_module, 'early_with_id'):
                game_module.early_with_id(game_id)
            elif hasattr(game_module, 'early'):
                game_module.early()

        elif stage == 'main':
            if hasattr(game_module, 'main_with_id'):
                game_module.main_with_id(game_id)
            else:
                game_module.main()
    except ImportError:
        log.info(
            f'No {stage} stage {scope} {fix_type} found for {get_game_name()} ({game_id})'
        )
        return False
    return True


def run_fix(game_id: str, *, stage: str) -> None:
    """Loads a gamefix module by it's gameid

    local fixes prevent global fixes from being executed
    """
    # STEAM_COMPAT_APP_ID triggers some fixes inside the proton script / Wine. Set it based on the game ID
    # This isn't a *great* place for this, but arguably, setting this variable is its own kind of fix
    split_id = game_id.split('-')
    maybe_steam_id = split_id[1] if len(split_id) > 1 else None
    if maybe_steam_id and maybe_steam_id.isnumeric():
        os.environ['STEAM_COMPAT_APP_ID'] = maybe_steam_id

    if config.main.enable_checks:
        run_checks()

    # execute default.py (local)
    if not _run_fix_local(game_id, stage, True) and config.main.enable_global_fixes:
        _run_fix(game_id, stage, True)  # global

    # execute <game_id>.py (local)
    if not _run_fix_local(game_id, stage, False) and config.main.enable_global_fixes:
        _run_fix(game_id, stage, False)  # global


def _entry_check() -> bool:
    """Checks if the gamefix should run"""
    check_args = [
        'iscriptevaluator.exe' in sys.argv[2],
        'getcompatpath' in sys.argv[1],
        'getnativepath' in sys.argv[1],
    ]

    if any(check_args):
        log.debug(str(sys.argv))
        log.debug('Not running protonfixes for setup runs')
        return False

    version = ProtonVersion.from_version_file()
    log.info(
        f'Running protonfixes on "{version.version_name}", build at {version.build_date}.'
    )
    return True


def early() -> None:
    """Runs the early part of a gamefix"""
    if not _entry_check():
        return
    run_fix(get_game_id(), stage='early')


def main() -> None:
    """Runs the main part of a gamefix"""
    if not _entry_check():
        return
    run_fix(get_game_id(), stage='main')
