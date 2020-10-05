# flake8: noqa

"""Finesse is a Python package for simulating interferometers in the frequency-domain."""

import configparser
import logging
import locale
import os
import shutil


# For some reason, a map of log level names to ints is not available in the logging module.
_LOGLEVELS = {
    "notset": 0,
    "debug": 10,
    "info": 20,
    "warning": 30,
    "error": 40,
    "critical": 50,
}


def add_log_handler(
    logger, handler, format_str="%(name)-25.25s:%(levelname)-8.8s: %(message)s"
):
    """Add log handler to specified logger."""
    handler.setFormatter(logging.Formatter(format_str))
    logger.addHandler(handler)


def set_log_verbosity(level, logger=None):
    """Enable logging to stdout with a certain level"""
    if logger is None:
        logger = LOGGER

    try:
        # Convert log level name to number, if the name exists in the log level dict.
        level = _LOGLEVELS[level.casefold()]
    except (KeyError, AttributeError):
        pass

    logger.setLevel(level)


# Suppress warnings when code does not include a handler. This is the catch-all root logger.
logging.getLogger().addHandler(logging.NullHandler())

# Create base logger for the package.
LOGGER = logging.getLogger(__name__)
DEFAULT_HANDLER = logging.StreamHandler()
add_log_handler(LOGGER, DEFAULT_HANDLER)
set_log_verbosity(logging.WARNING)

# Set default locale (required for number formatting in log warnings).
locale.setlocale(locale.LC_ALL, "")

APP_NAME = "finesse"


def get_config_path():
    r"""Retrieves the path to the config folder for Finesse.

    .. rubric:: Windows

        ``C:\Users\user\AppData\Roaming\finesse``

    .. rubric:: Unix (including Mac OS X)

        ``~/.config/finesse``

    Returns
    -------
    path : str
        The path to the Finesse config folder.
    """
    return os.path.join(
        os.environ.get("APPDATA")
        or os.environ.get("XDG_CONFIG_HOME")
        or os.path.join(os.environ["HOME"], ".config"),
        "finesse",
    )


def __write_config_file():
    configpath = get_config_path()

    os.makedirs(configpath, exist_ok=True)

    # make the package config file - any changes made to __generate_default_config_file
    # will correspondingly change the contents of the package finesse.ini file
    default_ini_file = os.path.join(os.path.dirname(__file__), "finesse.ini")
    LOGGER.info("Generating default config file.")
    __generate_default_config_file(default_ini_file)

    # update the default config file stored in users config path
    confpath_default_ini_file = os.path.join(configpath, "default.ini")
    LOGGER.info(
        "Copying default ini file from package to %s", confpath_default_ini_file
    )
    shutil.copyfile(default_ini_file, confpath_default_ini_file)

    confpath_usr_ini_file = os.path.join(configpath, "usr.ini")
    # make a copy of the default config file to use as users config file
    # if it doesn't already exist -- this ensures that any changes a user
    # makes to their config file (in configpath) are preserved
    if not os.path.exists(confpath_usr_ini_file):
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
    package_ini_file = os.path.join(os.path.dirname(__file__), "finesse.ini")
    with open(package_ini_file) as pif:
        config.read_file(pif)

    configpath = get_config_path()
    default_ini_file = os.path.join(configpath, "default.ini")
    usr_ini_file = os.path.join(configpath, "usr.ini")
    local_ini_file = "finesse.ini"

    # Attempt to read in a config file starting with configpath/default.ini,
    # then configpath/usr.ini and finally finesse.ini in local directory. Any
    # file successfully loaded takes precedence over the files previously parsed.
    parsed = config.read([default_ini_file, usr_ini_file, local_ini_file])
    if not parsed:
        LOGGER.warn(
            "Could not find a finesse config file in:\n"
            "    1) the current working directory (i.e. %s), OR\n"
            "    2) the config path (i.e. %s)\n\n"
            "Falling back to the package config file.",
            os.path.join(os.getcwd(), "finesse.ini"),
            configpath,
        )
    else:
        LOGGER.info(f"Parsed config options from the following files: {parsed}")

    return config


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


def show_tracebacks(show_tb=True):
    """Configure whether to show tracebacks in full form or just as a single error message.

    Parameters
    ----------
    show_tb : bool, optional
        Whether to show tracebacks; defaults to True.
    """
    tb = TracebackHandler()
    tb.show_tb = show_tb


def tb():
    """Show the last traceback in full."""
    tb = TracebackHandler()
    tb.show_last()


# Set version.
try:
    from .version import version as __version__
except ImportError:
    # Fallback to default.
    __version__ = "?.?.?"
    LOGGER.debug(
        f"Can't determine Finesse version. Falling back to default, {__version__}."
    )


PROGRAM = "finesse"
DESCRIPTION = "Simulation program for laser interferometers."
