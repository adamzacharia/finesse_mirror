"""
Transmissive optical components which focus or disperse light beams.
"""

import numpy as np
from .general import CouplingType, InteractionType, Connector, NodeDirection, NodeType

class Lens(Connector):
    """
    A class representing a thin lens optical component with
    an associated focal length.
    """
    def __init__(self, name, f=np.inf):
        """Constructs a new `Lens` instance with the specified
        properties.

        Parameters
        ----------
        name : str
            Name of newly created `Lens` instance.

        f : float, optional
            Focal length of the lens in metres, defaults
            to infinity.
        """
        super().__init__(name)

        self.f = f

        self._add_port("p1", NodeType.OPTICAL)
        self.p1._add_node('i', NodeDirection.INPUT)
        self.p1._add_node('o', NodeDirection.OUTPUT)

        self._add_port("p2", NodeType.OPTICAL)
        self.p2._add_node('i', NodeDirection.INPUT)
        self.p2._add_node('o', NodeDirection.OUTPUT)

        # optic to optic couplings
        self._register_node_coupling(self.p1.i, self.p2.o,
                                     interaction_type=InteractionType.TRANSMISSION)
        self._register_node_coupling(self.p2.i, self.p1.o,
                                     interaction_type=InteractionType.TRANSMISSION)

    @property
    def f(self):
        """The focal length in metres.

        :getter: Returns the focal length of the lens (in metres).
        :setter: Sets the focal length of the lens.
        """
        return self.__f

    @f.setter
    def f(self, value):
        if not value > 0.0:
            raise ValueError("Focal length of lens must be positive, non-zero.")
        self.__f = value
        self._recompute_abcd = True
        if self.has_model:
            self._model._retrace_required = True

    def ABCD(self, from_node, to_node, direction='x'):
        r"""Computes and returns the ABCD matrix of the lens. This is
        given by,

        .. math::
            M = \begin{pmatrix}
                    1 & 0 \\
                    -\frac{1}{f} & 1
                \end{pmatrix},

        where :math:`f` is the focal length of the lens.

        Parameters
        ----------
        from_node : :class:`.OpticalNode`
            Node to trace from.

        to_node : :class:`.OpticalNode`
            Node to trace to.

        direction: str, optional
            Direction of ABCD matrix computation, default is 'x'.

        Raises
        ------
        err : :class:`.NodeException`
            If either `from_node` or `to_node` are not in ``self.nodes``
            or if `from_node` and `to_node` are both inputs or both outputs.
        """
        self._ABCD_prechecks(from_node, to_node)

        return np.matrix(
            [
                [1.0, 0.0],
                [-1.0/self.__f, 1.0]
            ]
        )

    def _on_build(self, sim):
        self.__I = np.eye(sim.homs.shape[0], dtype=np.complex128)

    def _fill_matrix(self, sim, carrier=None):
        for freq in sim.frequencies:
            sim[(self, "p1.i->p2.o", freq, freq)][:] = self.__I
            sim[(self, "p2.i->p1.o", freq, freq)][:] = self.__I
