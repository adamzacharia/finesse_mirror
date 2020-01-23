"""
"""

import enum
import logging

LOGGER = logging.getLogger(__name__)


class SpatialType(enum.Enum):
    """The spatial type of the model - i.e. either plane wave or modal based."""

    PLANE = 0
    MODAL = 1


class TraceType(enum.Enum):
    """Enum determining the type of tracing algorithm
    to be run by a :class:`.Tracer` object.
    """

    SIMULATION = 0
    UTILITY = 1
    RT_ABCD = 2
    ABCD = 3
    CAVPOWER = 4
