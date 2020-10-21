"""
Tasks involving tracing beams and computing ABCD matrices.
"""

import logging
import finesse

LOGGER = logging.getLogger(__name__)


def beam_trace(model, **kwargs):
    """Executes a :class:`.BeamTrace` analysis on a model.

    Other Parameters
    ----------------
    **kwargs
        Arguments to pass to the beam trace routine. See :meth:`~.Model.beam_trace` for the
        available options.

    Returns
    -------
    out : :class:`.SimulationTraceSolution`
        The solution object for the model beam trace.
    """
    analysis = finesse.analysis.actions.BeamTrace("beam_trace", **kwargs)
    return analysis.run(model).get(analysis.name)


def abcd(model, **kwargs):
    """Executes a :class:`.ABCD` analysis on a model.

    Other Parameters
    ----------------
    **kwargs
        Arguments to pass to the ABCD routine. See :meth:`~.Model.ABCD` for the available options.

    Returns
    -------
    out : :class:`numpy.ndarray` (or two element tuple of this type)
        If `direction` argument was not specified then a two-element
        tuple of the ABCD matrices for both the tangential and sagittal
        planes is returned, otherwise a single one of these is returned
        corresponding to the `direction` given.
    """
    analysis = finesse.analysis.actions.ABCD("abcd_trace", **kwargs)
    return analysis.run(model).get(analysis.name)
