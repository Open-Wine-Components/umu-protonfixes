"""Starts the protonfix module and runs fixes after pre-flight-checks"""

import os
import sys
import traceback
from collections.abc import Callable

from . import fix
from . import upscalers
from .logger import log
from .util import check_verb_requirements
from .utilities import (
    setup_frame_rate,
    setup_local_shader_cache,
    setup_mount_drives,
    winetricks,
)
from .zenity import ZenityWaitDialog

sys.path.insert(
    0,
    f'{os.path.dirname(os.path.realpath(__file__))}/_vendor',  # noqa: PTH120
)

bin_dir: str = f'{os.path.dirname(os.path.realpath(__file__))}/files/bin'
i386_lib_dir: str = (
    f'{os.path.dirname(os.path.realpath(__file__))}/files/lib/i386-linux-gnu'
)
x86_64_lib_dir: str = (
    f'{os.path.dirname(os.path.realpath(__file__))}/files/lib/x86_64-linux-gnu'
)
aarch64_lib_dir: str = (
    f'{os.path.dirname(os.path.realpath(__file__))}/files/lib/aarch64-linux-gnu'
)


def check_conditions() -> bool:
    """Determine if the actual game was executed and protonfixes isn't deactivated.

    Returns:
        bool: True, if the fix should be executed.

    """
    return (
        len(sys.argv) >= 1
        and 'STEAM_COMPAT_DATA_PATH' in os.environ
        and 'waitforexitandrun' in sys.argv[1]
    )


def check_disabled() -> bool:
    """Determine if protonfixes has been explicitly disabled

    Returns:
        bool : True if fix execution is disabled from the environment
    """
    return (
        'PROTONFIXES_DISABLE' in os.environ and os.environ['PROTONFIXES_DISABLE'] != '0'
    )


def check_iscriptevaluator() -> bool:
    """Determine if we were invoked while running "iscriptevaluator.exe".

    Returns:
        bool: True, if we were invoked while running "iscriptevaluator.exe".

    """
    return len(sys.argv) >= 3 and 'iscriptevaluator.exe' in sys.argv[2]


def execute_early() -> None:
    """Execute the early part of protonfixes"""
    if check_iscriptevaluator():
        log.debug('Skipping fix execution. We are running "iscriptevaluator.exe".')
    elif not check_conditions():
        log.warn('Skipping fix execution. Execution conditions are not satisfied.')
    elif check_disabled():
        log.warn('Skipping fix execution. Explicitly disabled from the environment.')
    else:
        check_verb_requirements()
        fix.early()


execute_early()


def setup(
    env: dict,
    bin_path_var: str,
    lib_path_var: str,
    func: Callable[[dict, str, str, str], None],
) -> None:
    """Setup PATH and LD_LIBRARY_PATH to include protonfixes's binary and library paths"""
    func(env, bin_path_var, bin_dir, ':')
    func(env, lib_path_var, f'{x86_64_lib_dir}:{aarch64_lib_dir}:{i386_lib_dir}', ':')


def execute() -> None:
    """Execute protonfixes"""
    if check_iscriptevaluator():
        log.debug('Skipping fix execution. We are running "iscriptevaluator.exe".')
    elif not check_conditions():
        log.warn('Skipping fix execution. Execution conditions are not satisfied.')
    elif check_disabled():
        log.warn('Skipping fix execution. Explicitly disabled from the environment.')
    else:
        dialog = None
        umu_id = os.environ.get('UMU_ID', '') or 'umu-default'
        # TODO: remove the `STORE` fallback after further refactors
        # umu_store = os.environ.get('UMU_STORE', os.environ.get('STORE', '')) or 'umu'
        if umu_id != 'winetricks-gui':
            dialog = ZenityWaitDialog(os.path.join(bin_dir, 'zenity'))
        try:
            if isinstance(dialog, ZenityWaitDialog):
                dialog.start(text=f'Installing fixes for "{umu_id}", please wait...')
            fix.main()

        except Exception:
            sys.stderr.write('ProtonFixes ' + traceback.format_exc())
            sys.stderr.flush()

        finally:
            if isinstance(dialog, ZenityWaitDialog):
                dialog.stop()


def setup_upscalers(
    compat_config: set, env: dict, compat_dir: str, prefix_dir: str
) -> None:
    """Execute upscaler setup"""
    if check_iscriptevaluator():
        log.debug('Skipping upscaler setup. We are running "iscriptevaluator.exe".')
    elif not check_conditions():
        log.warn('Skipping upscaler setup. Execution conditions are not satisfied.')
    elif upscalers.check_upscalers_disabled():
        log.warn('Skipping upscaler setup. Explicitly disabled from the environment.')
    else:
        upscalers.setup_upscalers(compat_config, env, compat_dir, prefix_dir)


__all__ = [
    'setup',
    'execute',
    'setup_frame_rate',
    'setup_local_shader_cache',
    'setup_mount_drives',
    'setup_upscalers',
    'winetricks',
]
