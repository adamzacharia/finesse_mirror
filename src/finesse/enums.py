"""
"""

import enum
import logging

LOGGER = logging.getLogger(__name__)


@enum.unique
class BeamParamSetState(enum.Enum):
    """
    Enum describing how the q (beam-parameter) value
    of a :class:`.Node` instance has been set.
    """

    USER = 0
    USER_TRACED = 1
    AUTO = 2
    NOTSET = 3


@enum.unique
class SpatialType(enum.Enum):
    """The spatial type of the model - i.e. either plane wave or modal based."""

    PLANE = 0
    MODAL = 1


@enum.unique
class TraceType(enum.Enum):
    """Enum determining the type of tracing algorithm
    to be run by a :class:`.Tracer` object.
    """

    SIMULATION = 0
    CAVITY_INTERNAL = 1
    UTILITY = 2
    RT_ABCD = 3
    ABCD = 4
    CAVPOWER = 5
