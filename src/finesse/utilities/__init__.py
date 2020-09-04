"""
Useful common utility functions and classes used throughout the
Finesse package.

Listed below are all the sub-modules of the ``utilities`` module with
a brief description of the contents of each.
"""

# TODO: sort out which things get imported at the module level here
from finesse.utilities.components import refractive_index
from finesse.utilities.homs import make_modes, insert_modes
from finesse.utilities.misc import (
    check_name,
    pairwise,
    valid_name,
    ngettext,
    is_iterable,
)
from finesse.utilities.units import SI, SI_LABEL, SI_VALUE

__all__ = (
    "refractive_index",
    "make_modes",
    "insert_modes",
    "check_name",
    "pairwise",
    "valid_name",
    "ngettext",
    "is_iterable",
    "SI",
    "SI_LABEL",
    "SI_VALUE",
)
