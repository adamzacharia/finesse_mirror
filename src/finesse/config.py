"""Configuration tools."""

# NOTE: this module gets imported by `finesse` directly, so cannot itself import from
# `finesse` and cannot import packages that themselves import from `finesse`.
import os
from pathlib import Path
import importlib.resources
from configparser import RawConfigParser
import logging

from .utilities import option_list
from .datastore import init_singleton


def config_instance():
    """The Finesse configuration object for the current session.

    Returns
    -------
    :class:`._FinesseConfig`
        The Finesse configuration object, with interface identical to that of a
        :py:class:`configparser.RawConfigParser`.
    """
    return init_singleton(_FinesseConfig)


def configure(plotting=False, log_level=None, tracebacks=None):
    """Configure common Finesse runtime options.

    Parameters
    ----------
    plotting : bool, optional
        Initialize Finesse plot theme for display.

    log_level : str, optional
        Print log messages to :py:class:`sys.stderr` with the specified level. The
        standard log levels "debug", "info", "warning", "error" and "critical" are
        supported, as are their corresponding level numbers (see :py:mod:`logging`). If
        not specified, the logging system may still be set up depending on the the
        environment in which you are running Finesse (see notes).

    tracebacks : bool, optional
        Show full tracebacks for parser errors. If not specified, the traceback setting
        will be determined depending on the environment in which you run Finesse.

    Notes
    -----
    Even if `log_level` is not specified, if Finesse is being run from an interactive
    environment (determined via :func:`is_interactive`), logging may still be configured
    to send log messages with level `warning` or higher to :py:class:`sys.stderr`. In
    contrast, if Finesse is not being run in an interactive environment and no handler
    is configured, a :py:class:`logging.NullHandler` is added to avoid warnings being
    issued of uncaught log messages (see
    https://docs.python.org/3.9/howto/logging.html#configuring-logging-for-a-library).

    The following table shows the log handler configured in various circumstances:

    +--------------+------------+----------+-----------------------------------------------------+
    | Interactive? | Log level  | Existing | Added handler and level                             |
    |              | specified? | handler? |                                                     |
    +==============+============+==========+=====================================================+
    | no           | no         | no       | :py:class:`~logging.NullHandler`                    |
    +--------------+------------+----------+-----------------------------------------------------+
    | no           | no         | yes      | `-`                                                 |
    +--------------+------------+----------+-----------------------------------------------------+
    | no           | yes        | no       | :class:`._FinesseStreamHandler`, user defined level |
    +--------------+------------+----------+-----------------------------------------------------+
    | no           | yes        | yes      | :class:`._FinesseStreamHandler`, user defined level |
    +--------------+------------+----------+-----------------------------------------------------+
    | yes          | no         | no       | :class:`._FinesseStreamHandler`, default level      |
    +--------------+------------+----------+-----------------------------------------------------+
    | yes          | no         | yes      | `-`                                                 |
    +--------------+------------+----------+-----------------------------------------------------+
    | yes          | yes        | no       | :class:`._FinesseStreamHandler`, user defined level |
    +--------------+------------+----------+-----------------------------------------------------+
    | yes          | yes        | yes      | :class:`._FinesseStreamHandler`, user defined level |
    +--------------+------------+----------+-----------------------------------------------------+
    """
    # NOTE: Before modifying this function, note that this function may be called
    # multiple times and should therefore remain idempotent.

    from .environment import is_interactive, show_tracebacks

    config = config_instance()
    # Get the top level package logger.
    package_logger = logging.getLogger(__package__)

    has_other_handler = False
    default_handler = None
    for hdlr in package_logger.handlers:
        if type(hdlr) is _FinesseStreamHandler:
            # A handler has already been configured by this function.
            if default_handler:
                # We've already seen this handler type!
                raise Exception(
                    f"Cannot have multiple instances of {_FinesseStreamHandler}"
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
            # Configure the Finesse package logger with the specified level.
            cfg_level = log_level
    else:
        if is_interactive():
            # Configure with the user's specified level if specified, otherwise default
            # to warning.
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
            default_handler = _FinesseStreamHandler()
            default_handler.setFormatter(
                logging.Formatter(config["logging"]["log_format"])
            )
            package_logger.addHandler(default_handler)

        try:
            # Convert level name to uppercase.
            cfg_level = cfg_level.upper()
        except AttributeError:
            # Probably a number.
            pass

        package_logger.setLevel(cfg_level)

    if add_null:
        # If we got here, the user is not running interactively and has not specified a
        # log level. We still add a catch-all log handler to the Finesse package logger
        # to prevent warnings being issued in the event that the user has not configured
        # any other root logger. See
        # https://docs.python.org/3.9/howto/logging.html#configuring-logging-for-a-library.
        package_logger.addHandler(logging.NullHandler())

    if plotting:
        from finesse.plotting import init as init_plotting

        init_plotting(mode="display")

    if tracebacks is None:
        tracebacks = not is_interactive()

    show_tracebacks(tracebacks)


class _FinesseStreamHandler(logging.StreamHandler):
    """Finesse stream handler.

    This class is identical to the Python :py:class:`~logging.StreamHandler`. It is used
    as a way to distinguish between user logging handlers and the one automatically
    configured by :func:`.configure`.
    """


class _FinesseConfig(RawConfigParser):
    """The built-in and user configuration for Finesse.

    Do not instantiate this class directly; use :func:`config_instance`.
    """

    # Order in which user configs are loaded.
    _USER_CONFIG_LOAD_ORDER = ["user_config_path", "cwd_config_path"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.write_user_config()
        self._load_finesse_configs()

    @classmethod
    def user_config_paths(cls):
        return {
            config: getattr(cls, config)() for config in cls._USER_CONFIG_LOAD_ORDER
        }

    @classmethod
    def user_config_path(cls):
        return cls.user_config_dir() / "usr.ini"

    @classmethod
    def cwd_config_path(cls):
        return Path.cwd() / "finesse.ini"

    @classmethod
    def user_config_dir(cls):
        r"""The path to the user's config directory for Finesse.

        The exact path is determined by the current platform and the presence of certain
        environment variables:

        .. rubric:: Windows

        A folder called ``finesse`` in the folder pointed to by the environment variable
        ``%APPDATA`` (usually ``%HOMEPATH%\AppData\Roaming``).

        .. rubric:: POSIX (including Mac OS X and WSL)

        A directory called ``finesse`` inside either the path pointed to by the
        environment variable ``XDG_CONFIG_HOME`` or, if that value cannot be found or is
        empty, ``~/.config``.

        Returns
        -------
        :py:class:`pathlib.Path` or None
            The path to the Finesse config directory.

        Raises
        ------
        :py:class:`RuntimeError`
            If no config directory can be determined.
        """
        from .environment import IS_WINDOWS

        if IS_WINDOWS:
            try:
                config_dir = Path(os.environ["APPDATA"])
            except KeyError:
                # NOTE: we assume %APPDATA% always exists on any normal Windows machine,
                # which should be the case. If it's not, we might need to change Finesse
                # to handle having no user config path.
                raise RuntimeError(
                    r"The %APPDATA% environment variable is required for Finesse to "
                    r"store user configuration, but it was not found. Please ensure "
                    r"this environment variable exists in the environment in which "
                    r"Finesse is being run."
                )
        else:
            # Path.home() raises RuntimeError if no home is found.
            config_dir = Path(
                os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")
            )

        return config_dir / "finesse"

    @classmethod
    def write_user_config(cls, force=False):
        """Copy the default config files to the user's config directory."""
        logger = logging.getLogger(__name__)
        user_config_path = cls.user_config_path()

        if force or not user_config_path.is_file():
            # Copy barebone user config file contents into user's user config path.
            logger.info(f"Writing user config file to {user_config_path}.")

            user_config_path.parent.mkdir(parents=True, exist_ok=True)
            with user_config_path.open("wb") as fobj:
                fobj.write(importlib.resources.read_binary(__package__, "usr.ini.dist"))

    def _load_finesse_configs(self):
        """Read the built-in and any user configuration files.

        The built-in configuration is loaded first, then the user configuration files
        are loaded in the order specified in :attr:`.USER_PATHS`. This means user
        configuration options can overwrite built-in options, and options from later
        paths in :attr:`.USER_PATHS` can overwrite options from earlier paths.
        """
        user_config_paths = self.user_config_paths().values()

        # Load the bundled configuration.
        self.read_string(
            importlib.resources.read_text(__package__, "finesse.ini"),
            source="<bundled finesse.ini>",
        )

        # Parse all configurations, from lowest to highest priority.
        parsed = self.read(user_config_paths)

        if not parsed:
            paths = option_list(user_config_paths)

            raise ConfigNotFoundError(f"Could not find user config files at {paths}.")


class ConfigNotFoundError(Exception):
    """Indicates a Finesse configuration could not be loaded."""
