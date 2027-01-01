"""Load configuration settings for protonfixes"""

import os
from dataclasses import dataclass, field
from pathlib import Path

from .config_base import ConfigBase


def _get_xdg_dir(env_var: str, default: str) -> Path:
    """Resolve an XDG base directory per the XDG Base Directory Specification.

    Falls back to ``default`` when ``env_var`` is unset, empty, or not an
    absolute path.
    """
    value = os.getenv(env_var)
    if value:
        path = Path(value).expanduser()
        if path.is_absolute():
            return path
    return Path(default).expanduser()


def get_config_dir() -> Path:
    """Return the protonfixes config directory (`$XDG_CONFIG_HOME/protonfixes`)."""
    return _get_xdg_dir('XDG_CONFIG_HOME', '~/.config') / 'protonfixes'


def get_cache_dir() -> Path:
    """Return the protonfixes cache directory (`$XDG_CACHE_HOME/protonfixes`)."""
    return _get_xdg_dir('XDG_CACHE_HOME', '~/.cache') / 'protonfixes'


def get_localfixes_dir() -> Path:
    """Return the local gamefixes directory (`$XDG_CONFIG_HOME/protonfixes/localfixes`)."""
    return get_config_dir() / 'localfixes'


base_config = _get_xdg_dir('XDG_CONFIG_HOME', '~/.config')
base_cache = _get_xdg_dir('XDG_CACHE_HOME', '~/.cache')


class Config(ConfigBase):
    """Configuration for umu-protonfix"""

    @dataclass
    class MainSection:
        """General parameters

        Attributes:
            enable_checks (bool): Run checks (`checks.py`) before the fix is executed.
            enable_global_fixes (bool): Enables included fixes. If deactivated, only local fixes (`$XDG_CONFIG_HOME/protonfixes/localfixes`) are executed.

        """

        enable_checks: bool = True
        enable_global_fixes: bool = True

    @dataclass
    class PathSection:
        """Path parameters

        Attributes:
            cache_dir (Path): The path that should be used to create temporary and cached files.

        """

        cache_dir: Path = field(default_factory=get_cache_dir)

    main: MainSection
    path: PathSection

    def __init__(self, path: Path | None = None) -> None:
        """Initialize configuration from `path` or the XDG config file."""
        super().__init__(path if path is not None else get_config_dir() / 'config.ini')


config = Config()
