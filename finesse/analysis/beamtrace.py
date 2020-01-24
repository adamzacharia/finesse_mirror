"""
Tasks involving tracing beams and computing ABCD matrices.
"""

import logging

from finesse.analysis.base import BaseAnalysis


LOGGER = logging.getLogger(__name__)


class BeamTrace(BaseAnalysis):
    """Analysis for tracing the beam throughout an entire model."""

    def __init__(self, model, **kwargs):
        super().__init__(model)
        self.kwargs = kwargs

    def _run(self):
        self._solution = self.model.beam_trace(**self.kwargs)


class UtilityTrace(BaseAnalysis):
    """Perform a utility beam trace on a pre-defined path of a model."""

    def __init__(self, model, q_in, **kwargs):
        super().__init__(model)
        self.q_in = q_in
        self.kwargs = kwargs

    def _run(self):
        self._solution = self.model.utility_trace(self.q_in, **self.kwargs)


class ABCD(BaseAnalysis):
    """Compute a composite ABCD matrix over a given path of a model."""

    def __init__(self, model, **kwargs):
        super().__init__(model)
        self.kwargs = kwargs

    def _run(self):
        self._solution = self.model.ABCD(**self.kwargs)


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
    return BeamTrace(model, **kwargs).run()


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
    return UtilityTrace(model, q_in, **kwargs).run()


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
    return ABCD(model, **kwargs).run()
