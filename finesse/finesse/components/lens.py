import numpy as np
from .general import Connector

class Lens(Connector):
    """
    A class representing a thin lens optical component with
    an associated focal length.
    """
    def __init__(self, name, f):
        """Constructs a new `Lens` instance with the specified
        properties.

        Parameters
        ----------
        name : str
            Name of newly created `Lens` instance.

        f : float
            Focal length of the lens in metres.
        """
        super().__init__(name)

        self.f = f

        self._register_opt_node_in(1)
        self._register_opt_node_out(1)
        self._register_opt_node_in(2)
        self._register_opt_node_out(2)

        self._register_mech_node('z')

        self._register_node_coupling("a11", 1, 1)
        self._register_node_coupling("a22", 2, 2)
        self._register_node_coupling("a12", 1, 2)
        self._register_node_coupling("a21", 2, 1)

    @property
    def f(self):
        """The focal length in metres.

        :getter: Returns the focal length of the lens (in metres).
        :setter: Sets the focal length of the lens.
        """
        return self.__f

    @f.setter
    def f(self, value):
        if value > -1e-15 and value < 1e-15:
            raise ValueError("Focal length of lens must be non-zero.")
        self.__f = value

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
        from_node : :class:`.Node`
            Node to trace from.

        to_node : :class:`.Node`
            Node to trace to.

        direction: str, optional
            Direction of ABCD matrix computation, default is 'x'.

        Raises
        ------
        Exception
            If either `from_node` or `to_node` are not in ``self.nodes.values()``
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
        self.__I = np.eye(len(self._model.homs), dtype=np.complex128)

    def _fill_matrix(self, sim):
        for freq in sim.frequencies.values():
            sim[(self, "a12", freq, freq)][:] = self.__I
            sim[(self, "a22", freq, freq)][:] = self.__I
            sim[(self, "a12", freq, freq)][:] = self.__I
            sim[(self, "a21", freq, freq)][:] = self.__I
