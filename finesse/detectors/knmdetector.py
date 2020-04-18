"""
Direct probing of coupling coefficients.
"""

from finesse.detectors.general import Detector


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

    def __init__(self, name, node, coupling, n1, m1, n2, m2):
        Detector.__init__(self, name, node, label="Coupling coefficient")

        self.coupling = str(coupling)
        if not self.coupling.startswith("K"):
            self.coupling = f"K{self.coupling}"

        self.n1 = int(n1)
        self.m1 = int(m1)
        self.n2 = int(n2)
        self.m2 = int(m2)

        if any(k < 0 for k in (self.n1, self.m1, self.n2, self.m2)):
            raise ValueError("Mode indices cannot be negative.")

        self.__knm_matrix = None

    def _on_sim_start(self, DC, _):
        self.__knm_matrix = getattr(DC.ws[self._node.component], self.coupling)

    def get_output(self, _, __):
        """Retrieves the output of the coupling coefficient detector.

        This method will simply index the coupling coefficient corresponding
        to the mode indices given at construction time. No calculations are performed
        here, so this method is fast to execute.

        Returns
        -------
        out : complex
            The value of the coupling coefficient.
        """
        return self.__knm_matrix[(self.n1, self.m1, self.n2, self.m2)]
