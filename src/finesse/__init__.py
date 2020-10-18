# flake8: noqa

"""Finesse is a Python package for simulating interferometers in the frequency domain."""

import configparser
import logging
import locale
import os
from pathlib import Path
import importlib.resources


try:
    from .version import version as __version__
except ImportError:
    raise Exception("Could not find version.py. Ensure you have run setup.")

PROGRAM = __name__
DESCRIPTION = "Simulation program for laser interferometers."

# Suppress warnings when code does not include a handler. This is the catch-all root logger.
logging.getLogger().addHandler(logging.NullHandler())

# Get logger for base finesse package.
LOGGER = logging.getLogger(__name__)

# Set default locale (required for number formatting in log warnings).
locale.setlocale(locale.LC_ALL, "")


def get_config_path():
    r"""Retrieves the path to the config directory for Finesse.

    .. rubric:: Windows

        ``C:\Users\user\AppData\Roaming\finesse``

    .. rubric:: Unix (including Mac OS X)

        ``~/.config/finesse``

    Returns
    -------
    path : :py:class:`pathlib.Path`
        The path to the Finesse config directory.
    """
    config_dir = Path(
        os.environ.get("APPDATA")
        or os.environ.get("XDG_CONFIG_HOME")
        or Path(os.environ["HOME"]) / ".config"
    )

    return config_dir / PROGRAM


def write_user_config_files(force=False):
    """Copy the default config files to the user's config directory."""
    # Load the default config.
    default_config = importlib.resources.read_binary(__package__, "finesse.ini.dist")

    # Copy the default package config file contents into the user's default config path.
    LOGGER.info(f"Writing default config file to {CONFIG_PATHS['user_default']}.")
    CONFIG_PATHS["user_default"].parent.mkdir(parents=True, exist_ok=True)
    with CONFIG_PATHS["user_default"].open("wb") as fobj:
        fobj.write(default_config)

    if force or not CONFIG_PATHS["user_custom"].is_file():
        # Load the barebone user config.
        default_usr_config = importlib.resources.read_binary(
            __package__, "usr.ini.dist"
        )
        # Copy the barebone user config file contents into the user's user config path.
        LOGGER.info(f"Writing user config file to {CONFIG_PATHS['user_custom']}.")
        CONFIG_PATHS["user_custom"].parent.mkdir(parents=True, exist_ok=True)
        with CONFIG_PATHS["user_custom"].open("wb") as fobj:
            fobj.write(default_usr_config)


def __read_config():
    config = configparser.ConfigParser()
    parsed = config.read(CONFIG_PATHS.values())

    if not parsed:
        LOGGER.error(
            f"Could not find a finesse config file in:\n"
            f"    1) the current working directory (i.e. {CONFIG_PATHS['current_directory']}),\n"
            f"    2) the custom user config path (i.e. {CONFIG_PATHS['user_custom']}), OR\n"
            f"    3) the default user config path (i.e. {CONFIG_PATHS['user_default']})\n\n"
            f"{PROGRAM} cannot continue with a configuration, and so will now exit."
        )

        import sys

        sys.exit(1)

    LOGGER.info(f"Parsed config options from the following files: {parsed}")

    return config


def show_tracebacks(show_tb=None):
    """Get or set whether to show tracebacks in full form or just as a single error message.

    Parameters
    ----------
    show_tb : bool, optional
        Set whether to show tracebacks; defaults to None, which doesn't change the current setting.

    Returns
    -------
    bool
        The current setting value (if `show_tb` was set) or the previous setting value (if `show_tb`
        was set).
    """
    tb = TracebackHandler()
    old = tb.show_tb

    if show_tb is not None:
        tb.show_tb = show_tb

    return old


def tb():
    """Show the last traceback in full."""
    tb = TracebackHandler()
    tb.show_last()


_USER_CONFIG_PATH = get_config_path()
# Config file paths, in ascending order of priority (highest last).
CONFIG_PATHS = {
    "user_default": _USER_CONFIG_PATH / "default.ini",
    "user_custom": _USER_CONFIG_PATH / "usr.ini",
    "current_directory": Path.cwd() / "finesse.ini",
}

write_user_config_files()
_CONFIG = __read_config()

# TODO: decide what is to be exposed by "import finesse"
from finesse.constants import values as constants
from finesse.element import ModelElement, Parameter, model_parameter, Rebuild
from finesse.gaussian import BeamParam
from finesse.model import Model
from finesse.enums import SpatialType
from finesse.plotting import init as init_plotting
from finesse.exceptions import TracebackHandler
