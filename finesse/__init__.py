"""
The ``finesse`` module collects the most commonly used classes and functions of
Finesse into a single namespace for convenience. Access to the full packages'
components can be obtained through directly importing the relevant sub-modules which
are listed in the table below.

.. autosummary::
    {contents}

--------

The sections below detail the available classes and functions exposed by this module.

{toc}
"""

import logging
import locale
from datetime import datetime

# TODO: decide what is to be exposed by "import finesse"
# - below seem fine so far but will want to add more
from .element import ModelElement, Parameter, model_parameter, Rebuild
from .gaussian import BeamParam
from .model import Model, SpatialType
from .simulation import Simulation, Output
from .plotting import init as init_plotting
    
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

# Set default locale (required for number formatting in log warnings).
locale.setlocale(locale.LC_ALL, "")

# Set version.
try:
    from .version import version, git_revision
    if git_revision == "Unknown":
        __version__ = version
    else:
        __version__ = "r" + git_revision
except Exception:
    # Fallback to default.
    __version__ = '?.?.?'

PROGRAM = "finesse"
DESCRIPTION = "Simulation program for laser interferometers."

if __doc__:
    def collect_submodules():
        import os
        #import finesse
        autodocs = ''
        submod_list = []
        for file in os.listdir(__file__.replace('__init__.py', '')):
            if file.endswith('.py') and file != '__init__.py':
                submod_list.append(file.split('.')[0])
            elif not '.' in file and file != 'SuiteSparse' and file != '__pycache__':
                if '__init__.py' in os.listdir(__file__.replace('__init__.py', file+'/')):
                    submod_list.append(file)
        # alphabetically sort sub-module list
        submod_list.sort()
        for submod in submod_list:
            autodocs += '\n\tfinesse.{}'.format(submod)
        return autodocs

    def compile_toc(entries):
        toc = ''
        for section, objs in entries:
            toc += '\n\n.. rubric:: {}\n\n'.format(section)
            #toc += '\n\n{}\n{}\n\n'.format(section, section_marker*len(section))
            toc += '.. autosummary::\n\n'
            for obj in objs:
                toc += '\t~{}.{}\n'.format(obj.__module__, obj.__name__)
        return toc

    # TODO: decide which of these, if any, are to be exposed
    # by "import finesse" - remove the ones which aren't from
    # the toc (anything not exposed by this module import should
    # not appear in the toc below)
    from finesse.utilities import check_name
    from finesse.components import Node, Connector

    toc = (
        ('Components', (
            Node, Connector,
        )),
        ('Element of a Model', (
            ModelElement,
        )),
        ('Gaussian Beams', (
            BeamParam,
        )),
        ('Configuration and Simulation Handlers', (
            Model, Simulation,
        )),
        ('Utilities', (
            check_name,
        )),
    )

    __doc__ = __doc__.format(
        contents=collect_submodules(),
        toc=compile_toc(toc)
    )
