import logging

from finesse.enums import TraceType

from finesse.analysis.base import BaseAnalysis


LOGGER = logging.getLogger(__name__)


class BeamTrace(BaseAnalysis):
    def __init__(self, model, **kwargs):
        super().__init__(model)
        self.kwargs = kwargs

    def _run(self):
        self._solution = self.model.beam_trace(**self.kwargs)


class UtilityTrace(BaseAnalysis):
    def __init__(self, model, trace_type=TraceType.UTILITY, **kwargs):
        super().__init__(model)
        if trace_type == TraceType.SIMULATION:
            raise ValueError("TraceType must not be SIMULATION.")

        self.trace_type = trace_type
        self.kwargs = kwargs

    def _run(self):
        if self.trace_type == TraceType.UTILITY:
            self._solution = self.model.beam_trace_path(**self.kwargs)
        elif self.trace_type == TraceType.ABCD:
            self._solution = self.model.ABCD(**self.kwargs)
