# flake8: noqa

"""Finesse is a Python package for simulating interferometers in the frequency domain."""

import sys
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
    logger = logging.getLogger(__name__)

    # Load the default config.
    default_config = importlib.resources.read_binary(__package__, "finesse.ini.dist")

    # Copy the default package config file contents into the user's default config path.
    logger.info(f"Writing default config file to {CONFIG_PATHS['user_default']}.")
    CONFIG_PATHS["user_default"].parent.mkdir(parents=True, exist_ok=True)
    with CONFIG_PATHS["user_default"].open("wb") as fobj:
        fobj.write(default_config)

    if force or not CONFIG_PATHS["user_custom"].is_file():
        # Load the barebone user config.
        default_usr_config = importlib.resources.read_binary(
            __package__, "usr.ini.dist"
        )
        # Copy the barebone user config file contents into the user's user config path.
        logger.info(f"Writing user config file to {CONFIG_PATHS['user_custom']}.")
        CONFIG_PATHS["user_custom"].parent.mkdir(parents=True, exist_ok=True)
        with CONFIG_PATHS["user_custom"].open("wb") as fobj:
            fobj.write(default_usr_config)


def __read_config():
    logger = logging.getLogger(__name__)
    config = configparser.RawConfigParser()
    parsed = config.read(CONFIG_PATHS.values())

    if not parsed:
        logger.error(
            f"Could not find a finesse config file in:\n"
            f"    1) the current working directory (i.e. {CONFIG_PATHS['current_directory']}),\n"
            f"    2) the custom user config path (i.e. {CONFIG_PATHS['user_custom']}), OR\n"
            f"    3) the default user config path (i.e. {CONFIG_PATHS['user_default']})\n\n"
            f"{PROGRAM} cannot continue with a configuration, and so will now exit."
        )

        sys.exit(1)

    logger.info(f"Parsed config options from the following files: {parsed}")

    return config


def is_interactive():
    """Check if Finesse is being run from an interactive environment.

    Returns
    -------
    bool
        `True` if a Jupyter notebook, Qt console or IPython shell is in use, `False` otherwise.
    """
    try:
        shell = get_ipython().__class__.__name__
        if shell == "ZMQInteractiveShell":
            return True  # Jupyter notebook or qtconsole
        elif shell == "TerminalInteractiveShell":
            return True  # Terminal running IPython
        else:
            return False  # Other type (?)
    except NameError:
        return False  # Probably standard Python interpreter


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


def configure(plotting=False, log_level=None, tracebacks=None):
    """Configure common Finesse runtime options.

    Parameters
    ----------
    plotting : bool, optional
        Initialize Finesse plot theme for display.

    log_level : str, optional
        Print log messages to :py:attr:`sys.stderr` with the specified level. The standard log
        levels "debug", "info", "warning", "error" and "critical" are supported, as are their
        corresponding level numbers (see :py:mod:`logging`). If not specified, the logging system
        may still be set up depending on the the environment in which you are running Finesse (see
        notes).

    tracebacks : bool, optional
        Show full tracebacks for parser errors. If not specified, the traceback setting will be
        determined depending on the environment in which you run Finesse.

    Notes
    -----
    Even if `log_level` is not specified, if Finesse is being run from an interactive environment
    (determined via :func:`is_interactive`), logging may still be configured to send log messages
    with level `warning` or higher to :py:attr:`sys.stderr`. Furthermore, if Finesse is not being
    run in an interactive environment and no handler is configured, a
    :py:class:`logging.NullHandler` is added to avoid warnings being issued of uncaught log
    messages (see https://docs.python.org/3.9/howto/logging.html#configuring-logging-for-a-library).

    The following table shows whether a log handler is configured:

        ============  ====================  =================  =======================  ================
        Interactive?  Log level specified?  Existing handler?  Add Finesse handler      Add null handler
        ============  ====================  =================  =======================  ================
        no            no                           no          no                       yes
        no            no                           yes         no                       no
        no            yes                          no          yes, user defined level  no
        no            yes                          yes         yes, user defined level  no
        yes           no                           no          yes, default level       no
        yes           no                           yes         yes, default level       no
        yes           yes                          no          yes, user defined level  no
        yes           yes                          yes         yes, user defined level  no
    """

    class FinesseStreamHandler(logging.StreamHandler):
        """Finesse stream handler."""

    # Get logger for base finesse package.
    logger = logging.getLogger(__name__)

    has_other_handler = False
    default_handler = None
    for hdlr in logger.handlers:
        if hdlr.__class__ is FinesseStreamHandler:
            # A handler has already been configured by this function.
            if default_handler:
                # We've already seen this handler type!
                raise Exception(
                    f"Cannot have multiple instances of {FinesseStreamHandler}"
                )

            default_handler = hdlr
        else:
            # There is already some other handler configured.
            has_other_handler = True

    cfg_level = None
    add_null = False

    if has_other_handler:
        # There is another handler configured, not by Finesse.
        if log_level is not None:
            # Configure the Finesse logger with the specified level.
            cfg_level = log_level
    else:
        if is_interactive():
            # Configure with the user's specified level if specified, otherwise default to warning.
            cfg_level = log_level if log_level is not None else "warning"
        else:
            if log_level is not None:
                cfg_level = log_level
            else:
                add_null = True

    if cfg_level is not None:
        # Configure the Finesse stream handler.
        if default_handler is None:
            # Create and add the handler to the logging system
            default_handler = FinesseStreamHandler()
            default_handler.setFormatter(
                logging.Formatter(_CONFIG["logging"]["log_format"])
            )
            logger.addHandler(default_handler)

        try:
            # Convert level name to uppercase.
            cfg_level = cfg_level.upper()
        except AttributeError:
            # Probably a number.
            pass

        default_handler.setLevel(cfg_level)

    if add_null:
        # If we got here, the user is not running interactively and has not specified a log level.
        # We still add a catch-all log handler to the root Finesse logger to prevent warnings being
        # issued in the event that the user has not configured any other root logger. See
        # https://docs.python.org/3.9/howto/logging.html#configuring-logging-for-a-library.
        logger.addHandler(logging.NullHandler())

    if plotting:
        from finesse.plotting import init as init_plotting

        init_plotting(mode="display")

    if tracebacks is None:
        tracebacks = is_interactive()

    show_tracebacks(tracebacks)


from .utilities import Singleton


class TracebackHandler(metaclass=Singleton):
    """Handler for user errors during parse and build.

    This detects the environment within which the user is running Finesse - either a normal Python
    terminal or script or within IPython or JupyterLab. Depending on the environment, either
    complete tracebacks are shown or else only the error message.

    The behaviour of this handler can be configured globally using :func:`~finesse.show_tracebacks`.

    This is a singleton.
    """

    def __init__(self):
        self.show_tb = False
        self.etype = None
        self.evalue = None
        self.tb = None
        self.stb = None
        self.text = None

        try:
            from IPython.core.ultratb import AutoFormattedTB

            self.a = AutoFormattedTB(
                mode="Context", color_scheme="Neutral", tb_offset=1
            )
        except ImportError:
            self.a = a

    def store_tb(self):
        import traceback

        self.etype, self.evalue, self.tb = sys.exc_info()

        if AutoFormattedTB is not None:
            self.stb = self.a.structured_traceback(
                self.etype, self.evalue, self.tb, tb_offset=1
            )
            self.text = self.a.stb2text(self.stb)
        else:
            self.text = traceback.format_exc()

    def get_stb(self):
        if self.show_tb:
            return self.stb
        else:
            return self.stb[-1:]

    def get_text(self):
        return self.text

    def show_last(self):
        print(self.text)


# Set default locale (required for number formatting in log warnings).
locale.setlocale(locale.LC_ALL, "")

_USER_CONFIG_PATH = get_config_path()
# Config file paths, in ascending order of priority (highest last).
CONFIG_PATHS = {
    "user_default": _USER_CONFIG_PATH / "default.ini",
    "user_custom": _USER_CONFIG_PATH / "usr.ini",
    "current_directory": Path.cwd() / "finesse.ini",
}

write_user_config_files()
_CONFIG = __read_config()

# Set up some sensible default runtime options.
configure()


# TODO: decide what is to be exposed by "import finesse"
from .constants import values as constants
from .element import ModelElement, Parameter, model_parameter, Rebuild
from .gaussian import BeamParam
from .model import Model
from .enums import SpatialType
from .plotting import init as init_plotting
