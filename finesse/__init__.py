"""
The ``finesse`` module collects the most commonly used classes and functions of
Finesse into a single namespace for convenience. Access to the full packages'
components can be obtained through directly importing the relevant sub-modules which
are listed in the table below.

.. autosummary::
    {contents}

--------
"""

import configparser
import logging
import locale
import os
import shutil
from datetime import datetime

def add_log_handler(logger, handler, format_str="%(name)-25.25s:%(levelname)-8.8s: %(message)s"):
    """Add log handler to specified logger."""
    handler.setFormatter(logging.Formatter(format_str))
    logger.addHandler(handler)

def set_log_verbosity(level, logger=None):
    """Enable logging to stdout with a certain level"""
    if logger is None:
        logger = LOGGER
    logger.setLevel(level)

# Suppress warnings when code does not include a handler. This is the catch-all root logger.
logging.getLogger().addHandler(logging.NullHandler())

# Create base logger for the package.
LOGGER = logging.getLogger(__name__)
add_log_handler(LOGGER, logging.StreamHandler())
set_log_verbosity(logging.WARNING)

# Set default locale (required for number formatting in log warnings).
locale.setlocale(locale.LC_ALL, "")

def _get_config_path():
    return os.path.join(
        os.environ.get('APPDATA') or
        os.environ.get('XDG_CONFIG_HOME') or
        os.path.join(os.environ['HOME'], '.config'),
        "finesse"
    )

def __write_config_file():
    configpath = _get_config_path()

    os.makedirs(configpath, exist_ok=True)

    default_ini_file = os.path.join(os.path.dirname(__file__), "finesse.ini")
    # TODO (sjr) need to add a step to generate the default file again (even
    #            if it already exists) if any changes have been made to the
    #            contents -- could just package finesse 3 with the default
    #            config file pre-made, but that feels less programmatic
    if not os.path.exists(default_ini_file):
        __generate_default_config_file()

    usr_ini_file = os.path.join(configpath, "finesse.ini")
    # TODO (sjr) add an update_config_file function which should update the
    #            users' finesse.ini file with any new options / arguments whilst
    #            preserving the changes they have made to existing options
    if not os.path.exists(usr_ini_file):
        shutil.copyfile(default_ini_file, usr_ini_file)

def __read_config_file():
    config = configparser.ConfigParser()

    # try to read in a config file from current working directory first
    if os.path.isfile("finesse.ini"):
        config.read("finesse.ini")

    # then try to read from $XDG_CONFIG_HOME/finesse/finesse.ini (Unix)
    # or %APPDATA%\finesse\finesse.ini (Windows)
    else:
        configpath = _get_config_path()

        usr_ini_file = os.path.join(configpath, "finesse.ini")
        if os.path.exists(usr_ini_file):
            config.read(usr_ini_file)

        # finally get the config file within the package itself
        else:
            default_ini_file = os.path.join(os.path.dirname(__file__), "finesse.ini")

            if os.path.exists(default_ini_file):
                config.read(default_ini_file)
            else:
                LOGGER.error("Unable to find a finesse.ini config file!")

    return config

def __generate_default_config_file():
    LOGGER.info("Generating default configuration file as it does not exist yet.")
    config = configparser.ConfigParser()

    # TODO (sjr) add more config options here as and when they are needed
    config['plotting'] = {'mpl_backend': '', 'style': ''}
    config['constants'] = {'lambda0': 1064e-9}

    path = os.path.join(os.path.dirname(__file__), "finesse.ini")
    with open(path, 'w') as configfile:
        config.write(configfile)

__write_config_file()
_CONFIG = __read_config_file()

# TODO: decide what is to be exposed by "import finesse"
# - below seem fine so far but will want to add more
from finesse.constants import values as constants
from finesse.element import ModelElement, Parameter, model_parameter, Rebuild
from finesse.gaussian import BeamParam
from finesse.model import Model
from finesse.enums import SpatialType
from finesse.plotting import init as init_plotting
from finesse.parse import parse
from finesse.kat import Kat


# Set version.
try:
    from .version import version as __version__
except ImportError:
    # Fallback to default.
    __version__ = '?.?.?'


PROGRAM = "finesse"
DESCRIPTION = "Simulation program for laser interferometers."

if __doc__:
    from finesse.utilities.misc import _collect_submodules

    def compile_toc(entries):
        toc = ''
        for section, objs in entries:
            toc += '\n\n.. rubric:: {}\n\n'.format(section)
            toc += '.. autosummary::\n\n'
            for obj in objs:
                toc += '\t~{}.{}\n'.format(obj.__module__, obj.__name__)
        return toc

    # TODO redo the summary of key exposed classes, functions in the documentation
    #      when the code is in a more stable state
    #from finesse.utilities import check_name
    #from finesse.components import Node, Connector

    #toc = (
    #    ('Components', (
    #        Node, Connector,
    #    )),
    #    ('Element of a Model', (
    #        ModelElement,
    #    )),
    #    ('Gaussian Beams', (
    #        BeamParam,
    #    )),
    #    ('Configuration and Simulation Handlers', (
    #        Model, Simulation,
    #    )),
    #    ('Utilities', (
    #        check_name,
    #    )),
    #)

    __doc__ = __doc__.format(
        contents=_collect_submodules(),
        #toc=compile_toc(toc)
    )
