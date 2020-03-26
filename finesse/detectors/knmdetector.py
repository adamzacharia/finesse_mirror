"""
Direct probing of coupling coefficients.
"""

from finesse.detectors.general import Detector


class KnmDetector(Detector):
    """
    Direct probe of coupling coefficients at a node for a given
    coupling direction and mode indices.
    """

    def __init__(self, name, node, coupling, n1, m1, n2, m2):
        """
        Constructs a new `KnmDetector` instance for the given `coupling`
        direction and set of mode indices.

        Parameters
        ----------
        name : str
            Unique name of the detector.

        node : :class:`.Node`
            Node to read output from.

        coupling : str
            Coupling direction string, e.g. "11" for coupling coefficients
            on reflection from the front surface of a mirror.

        n1, m1, n2, m2: int
            Mode indices of the coupling coefficient to retrieve.
        """
        Detector.__init__(self, name, node, label="Coupling coefficient")

        # TODO (sjr) some sanity checks on whether:
        # - node.component scatters modes (i.e. has Knm matrices)
        # - coupling string makes sense for the component

        self.coupling = str(coupling)
        if not self.coupling.startswith("K"):
            self.coupling = f"K{self.coupling}"

        self.n1 = int(n1)
        self.m1 = int(m1)
        self.n2 = int(n2)
        self.m2 = int(m2)

        if any(k < 0 for k in (self.n1, self.m1, self.n2, self.m2)):
            raise ValueError("Mode indices cannot be negative.")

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
        knm_matrix = getattr(self._node.component, self.coupling)
        return knm_matrix[(self.n1, self.m1, self.n2, self.m2)]
