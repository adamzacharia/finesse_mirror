from .general import Detector
from finesse.detectors.workspace import DetectorWorkspace


class MathDetectorWorkspace(DetectorWorkspace):
    """MathDetectorWorkspace."""

    def __init__(self, owner, sim):
        super().__init__(owner, sim, needs_carrier=True, needs_signal=False)
        self.expression = owner.expression
        # Get all the detectors in the expression
        self.detectors = [  # will select constants, whose value is a detector
            a for a in self.expression.all(lambda a: isinstance(a.value, Detector))
        ]
        out_wss = set(  # workspaces can be in both lists
            (*sim.readout_workspaces, *sim.detector_workspaces)
        )
        # find the workspaces for the detectors
        self.dws = []
        for det in self.detectors:
            for ws in out_wss:
                if ws.oinfo.name == det.value.name:
                    self.dws.append(ws)
        self.set_output_fn(self.__output)

    def __output(self, ws):
        subs = {a: ws.get_output() for a, ws in zip(self.detectors, self.dws)}
        return ws.expression.eval(subs=subs)


class MathDetector(Detector):
    """A detector that performs some math operation and outputs the result."""

    def __init__(self, name, expression):
        super().__init__(name, dtype="O")
        self.expression = expression

    @property
    def needs_fields(self):
        return False

    @property
    def needs_trace(self):
        return False

    def _get_workspace(self, sim):
        return MathDetectorWorkspace(self, sim)
