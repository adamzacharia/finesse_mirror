"""
Contains the different analyses which can be performed on a model.

Listed below are all the sub-modules of the ``analysis`` module with
a brief description of the contents of each.
"""

from finesse.analysis.axes import (
    X0Axis as noxaxis,
    X1Axis as xaxis,
    X2Axis as x2axis,
    X3Axis as x3axis,
)

from finesse.analysis.beamtrace import (
    BeamTrace as beam_trace,
    UtilityTrace as utility_trace,
)
