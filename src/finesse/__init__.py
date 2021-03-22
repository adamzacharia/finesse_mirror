# flake8: noqa

"""Finesse is a Python package for simulating interferometers in the frequency
domain."""

import sys
import locale
import logging


PROGRAM = __name__
DESCRIPTION = "Simulation program for laser interferometers."

# Set the locale to the user's default (required for e.g. number formatting in log warnings).
locale.setlocale(locale.LC_ALL, "")

# Set the Finesse version.
try:
    from .version import version as __version__
except ImportError:
    raise Exception("Could not find version.py. Ensure you have run setup.")

# Set up some sensible default runtime options.
from .environment import is_interactive, show_tracebacks, tb
from .config import configure

if is_interactive():
    # The user has imported Finesse inside a notebook or similar interactive session.
    # Configure some aspects of Finesse automatically: pretty plots, suppress tracebacks
    # and set logging to emit warnings and above to stderr if the user hasn't already
    # configured a logger prior to importing.
    log_level = "warning" if not logging.getLogger(__package__).handlers else None
    configure(plotting=True, log_level=log_level, tracebacks=False)
else:
    # Run with defaults.
    configure()

# Import a bunch of other useful functions and classes into the top-level package.
from .constants import values as constants
from .parameter import Parameter, Rebuild, model_parameter
from .gaussian import BeamParam
from .model import Model
from .enums import SpatialType
