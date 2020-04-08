"""
Tasks involving tracing beams and computing ABCD matrices.
"""

import logging

LOGGER = logging.getLogger(__name__)


def beam_trace(model, **kwargs):
    """Executes a :class:`.BeamTrace` analysis on a model.

    Parameters
    ----------
    kwargs : dict
        Arguments to pass to the beam trace routine. See
        :meth:`Model.beam_trace` for the options available.

    Returns
    -------
    out : :class:`SimulationTraceSolution`
        The solution object for the model beam trace.
    """
    return finesse.analysis.actions.BeamTrace(**kwargs).run(model)


def utility_trace(model, q_in, **kwargs):
    """Executes a :class:`.UtilityTrace` analysis on a model.

    Parameters
    ----------
    kwargs : dict
        Arguments to pass to the utility trace routine. See
        :meth:`Model.utility_trace` for the options available.

    Returns
    -------
    out : :class:`UtilityTraceSolution`
        The solution object for the utility beam trace on the model.
    """
    return finesse.analysis.actions.UtilityTrace(q_in, **kwargs).run(model)


def abcd(model, **kwargs):
    """Executes a :class:`.ABCD` analysis on a model.

    Parameters
    ----------
    kwargs : dict
        Arguments to pass to the ABCD routine. See
        :meth:`Model.ABCD` for the options available.

    Returns
    -------
    out : :class:`numpy.ndarray` (or two element tuple of this type)
        If `direction` argument was not specified then a two-element
        tuple of the ABCD matrices for both the tangential and sagittal
        planes is returned, otherwise a single one of these is returned
        corresponding to the `direction` given.
    """
    return finesse.analysis.actions.ABCD(**kwargs).run(model)
