"""
Tools for tracing Gaussian beams through a Finesse :class:`.Model`
instance.

Listed below are all the sub-modules of the ``tracing`` module with
a brief description of the contents of each.

.. autosummary::
    :toctree: tracing/
    {contents}
"""

from finesse.tracing.beamtrace import BeamTrace
from finesse.tracing.tracer import Tracer, TraceType
from finesse.tracing.tracesolution import TraceSolution, TraceDataEntry

if __doc__:
    from finesse.utilities.misc import _collect_submodules

    __doc__ = __doc__.format(contents=_collect_submodules("tracing"))
