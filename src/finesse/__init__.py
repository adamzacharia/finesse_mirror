# flake8: noqa

"""Finesse is a Python package for simulating interferometers in the frequency domain."""

import configparser
import logging
import locale
import os
import shutil
from pathlib import Path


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

    return config_dir / "finesse"


def __write_config_file():
    configpath = get_config_path()
    configpath.mkdir(exist_ok=True)

    # Make the package config file - any changes made to __generate_default_config_file
    # will correspondingly change the contents of the package finesse.ini file.
    default_ini_file = os.path.join(os.path.dirname(__file__), "finesse.ini")
    LOGGER.info("Generating default config file.")
    __generate_default_config_file(default_ini_file)

    # Update the default config file stored in users config path.
    confpath_default_ini_file = configpath / "default.ini"
    LOGGER.info(f"Copying default ini file from package to {confpath_default_ini_file}")
    shutil.copyfile(default_ini_file, confpath_default_ini_file)

    confpath_usr_ini_file = configpath / "usr.ini"
    # Make a copy of the default config file to use as users config file
    # if it doesn't already exist -- this ensures that any changes a user
    # makes to their config file (in configpath) are preserved.
    if not confpath_usr_ini_file.is_file():
        shutil.copyfile(default_ini_file, confpath_usr_ini_file)


def __generate_default_config_file(path):
    config = configparser.ConfigParser()

    # TODO (sjr) add more config options here as and when they are needed
    config["plotting"] = {"mpl_backend": "", "style": ""}
    config["constants"] = {"lambda0": 1064e-9, "x_scale": 1e-9}

    config["locks"] = {"locksteps": 10000}
    config["klu"] = {"rcond_diff_lim": 0.1}

    with open(path, "w") as configfile:
        config.write(configfile)


def __read_config_file():
    config = configparser.ConfigParser()

    # Initialise the configuration options using the package config file as this
    # should always exist and will contain all up to date options. This ensures
    # that all options loaded from _CONFIG will be initialised, even if the user
    # has deleted an option (or multiple options) from their local config file.
    package_ini_file = Path(__file__).parent / "finesse.ini"
    with package_ini_file.open() as pif:
        config.read_file(pif)

    configpath = get_config_path()
    default_ini_file = configpath / "default.ini"
    usr_ini_file = configpath / "usr.ini"
    local_ini_file = Path.cwd() / "finesse.ini"

    # Attempt to read in a config file starting with configpath/default.ini,
    # then configpath/usr.ini and finally finesse.ini in local directory. Any
    # file successfully loaded takes precedence over the files previously parsed.
    parsed = config.read([default_ini_file, usr_ini_file, local_ini_file])
    if not parsed:
        LOGGER.warn(
            f"Could not find a finesse config file in:\n"
            f"    1) the current working directory (i.e. {local_ini_file}), OR\n"
            f"    2) the config path (i.e. {configpath})\n\n"
            f"Falling back to the package config file."
        )
    else:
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


__write_config_file()
_CONFIG = __read_config_file()

# TODO: decide what is to be exposed by "import finesse"
from finesse.constants import values as constants
from finesse.element import ModelElement, Parameter, model_parameter, Rebuild
from finesse.gaussian import BeamParam
from finesse.model import Model
from finesse.enums import SpatialType
from finesse.plotting import init as init_plotting
from finesse.exceptions import TracebackHandler
