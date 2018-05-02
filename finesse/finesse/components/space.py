from .general import Connector
from ..CMatrix import SubMatrixView
from ..freeze import canFreeze, Freezable
from ..utilities import check_name

import numpy as np


class Space(Connector):
    """
    A class representing a space between two components in the
    interferometer configuration, with a given length and index
    of refraction.

    Parameters
    ----------
    compA : finesse.components.Component
        First component to connect (source).
    
    portA : int
        Index of `compA` port to connect from.

    compB : finesse.components.Component
        Second component to connect (target).

    portB : int
        Index of `compB` port to connect to.

    name : str
        Name of newly created ``finesse.components.Space`` instance.
    
    L : float
        Length of newly created ``finesse.components.Space`` instance.

    nr : float
        Index of refraction of newly created ``finesse.components.Space`` instance.
    """
    def __init__(self, compA, portA, compB, portB, name=None, L=0, nr=1):
        if name is None:
            name = "s_{}_{}".format(compA.name, compB.name)

        super().__init__(name)

        portA = int(portA)
        portB = int(portB)

        self.nr = nr
        self.L  = L

        FromA = "{}o".format(portA)
        FromB = "{}o".format(portB)
        ToA   = "{}i".format(portA)
        ToB   = "{}i".format(portB)

        # This differs to how a component works.
        # A space doesn't own the Node, it just creates a reference to a node
        # already created by a component
        self._register_node(1, True,  compA.node(ToA))
        self._register_node(1, False, compA.node(FromA))
        self._register_node(2, True,  compB.node(ToB))
        self._register_node(2, False, compB.node(FromB))

        self._register_node_coupling("a12", "1o", "2i")
        self._register_node_coupling("a21", "2o", "1i")

    @property
    def L(self): return self.__L
    @L.setter
    def L(self, value): self.__L = value

    @property
    def nr(self): return self.__nr
    @nr.setter
    def nr(self, value): self.__nr = value
    def ABCD(self, from_node, to_node, direction='x'):
        r"""Computes and returns the ABCD matrix of this space component. This is
        given by,

        .. math::
            M_{s} = \begin{pmatrix}
                        1 & \frac{L}{n_r} \\
                        0 & 1
                    \end{pmatrix},

        where :math:`L` is the length of the space and :math:`n_r` is the index
        of refraction.

        Parameters
        ----------
        from_node : finesse.components.general.Node
            Node to compute ABCD matrix from.
        
        to_node : finesse.components.general.Node
            Node to compute ABCD matrix to.
        
        direction : str
            Direction of ABCD matrix computation.
        
        Returns
        -------
        The ABCD matrix (``np.matrix``) for this space object.
        """
        return np.matrix([[1.0, self.L/self.nr], [0.0, 1.0]])
        
    def _init_build(self, M):
        # Create a list for storing the matrix views
        for name in self._registered_connections:
            # Could probably be a fixed sized array here...
            setattr(self, "_" + name, [])

        # For each frequency we need to request a matrix of HOM
        for freq in range(len(self._model.frequencies)):
            for name in self._registered_connections:
                nio = self._registered_connections[name]

                idx = nio[0].findex(freq)
                odx = nio[1].findex(freq)

                # Then we get a view of the underlying matrix which
                # we set the values with. Store one for each frequency
                getattr(self, "_" + name).append(SubMatrixView(M, idx, odx, "{}__{}__{}".format(self.name, name, freq)))

    def _fill_matrix(self, M):
        I = np.eye(len(self._model.homs), dtype=np.complex128)

        for freq in range(len(self._model.frequencies)):
            self._a12[freq][:] = I
            self._a21[freq][:] = I