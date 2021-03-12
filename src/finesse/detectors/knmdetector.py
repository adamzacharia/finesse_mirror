"""
Direct probing of coupling coefficients.
"""

from finesse.detectors.general import Detector
from finesse.detectors.compute.amplitude import (
    KnmDetectorWorkspace,
    knm_detector_output,
)


class KnmDetector(Detector):
    """Direct probe of coupling coefficients at a node for a given coupling direction and mode \
    indices.

    Parameters
    ----------
    name : str
        Name of newly created KNM detector.

    node : :class:`.Node`
        Node to read output from.

    coupling : str
        Coupling direction string, e.g. "11" for coupling coefficients on reflection from the front
        surface of a mirror.

    n1, m1, n2, m2: int
        Mode indices of the coupling coefficient to retrieve.
    """

    def __init__(self, name, comp, coupling, n1, m1, n2, m2):
        Detector.__init__(self, name, label="Coupling coefficient")

        self.__comp = comp
        self.__coupling = str(coupling)
        if not self.__coupling.startswith("K"):
            self.__coupling = f"K{self.__coupling}"

        self.n1 = int(n1)
        self.m1 = int(m1)
        self.n2 = int(n2)
        self.m2 = int(m2)

        if any(k < 0 for k in (self.n1, self.m1, self.n2, self.m2)):
            raise ValueError("Mode indices cannot be negative.")

    @property
    def needs_trace(self):
        return True

    def _get_workspace(self, sim):
        for n, m in [(self.n1, self.m1), (self.n2, self.m2)]:
            index = self._model.mode_index_map.get((n, m))
            if index is None:
                raise ValueError(f"The mode ({n},{m}) is not in the model!")

        ws = KnmDetectorWorkspace(self, sim)
        ws.n1 = self.n1
        ws.m1 = self.m1
        ws.n2 = self.n2
        ws.m2 = self.m2

        comp_ws = list(filter(lambda x: x.owner == self.__comp, sim.workspaces))
        if not comp_ws:
            raise RuntimeError(
                f"Could not find {self.__comp.name} in simulation workspace"
            )

        ws.knm_matrix = getattr(comp_ws[0], self.__coupling)
        ws.set_output_fn(knm_detector_output)

        return ws
