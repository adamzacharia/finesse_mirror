"""
Space-type objects representing physical distances between components.
"""

import numpy as np

from finesse.components import Connector
from finesse.CMatrix import SubMatrixView
from finesse.freeze import canFreeze, Freezable
from finesse.utilities import check_name

class Space(Connector):
    """
    A class representing a space between two components in the
    interferometer configuration, with a given length and index
    of refraction.
    """
    def __init__(self, compA, portA, compB, portB, name=None, L=0, nr=1):
        """
        Constructs a new instance of `Space` with the specified properties.

        .. note::

            Construction of `Space` instances should not be done directly,
            they are generated automatically when calling :meth:`.Model.connect`
            or :meth:`.Model.chain`.

        Parameters
        ----------
        compA : :class:`.Connector`
            First component to connect (source).

        portA : int
            Index of `compA` port to connect from.

        compB : :class:`.Connector`
            Second component to connect (target).

        portB : int
            Index of `compB` port to connect to.

        name : str
            Name of newly created :class:`.Space` instance.

        L : float, optional
            Length of newly created :class:`.Space` instance, default is 0.0.

        nr : float, optional
            Index of refraction of newly created :class:`.Space` instance,
            default is unity.
        """
        if name is None:
            name = "s_{}_{}".format(compA.name, compB.name)

        super().__init__(name)

        portA = int(portA)
        portB = int(portB)

        self.nr = nr
        self.L  = L

        FromA = "n{}o".format(portA)
        FromB = "n{}o".format(portB)
        ToA   = "n{}i".format(portA)
        ToB   = "n{}i".format(portB)

        # This differs to how a component works.
        # A space doesn't own the Node, it just creates a reference to a node
        # already created by a component
        self._register_opt_node_out(1, compA.node(ToA))
        self._register_opt_node_in (1, compA.node(FromA))
        self._register_opt_node_out(2, compB.node(ToB))
        self._register_opt_node_in (2, compB.node(FromB))

        self._register_node_coupling("a12", 1, 2)
        self._register_node_coupling("a21", 2, 1)

    @property
    def L(self):
        """Length of the space (in metres).

        :getter: Returns the length of the space.
        :setter: Sets the length of the space.
        """
        return self.__L

    @L.setter
    def L(self, value): self.__L = value

    @property
    def nr(self):
        """
        Index of refraction of the space.

        :getter: Returns the refractive index of the space.
        :setter: Sets the refractive index of the space.
        """
        return self.__nr

    @nr.setter
    def nr(self, value): self.__nr = value

    def ABCD(self, from_node, to_node, direction='x'):
        r"""Computes and returns the ABCD matrix of this space component. This is
        given by,

        .. math::
            M = \begin{pmatrix}
                    1 & \frac{L}{n_r} \\
                    0 & 1
                \end{pmatrix},

        where :math:`L` is the length of the space and :math:`n_r` is the index
        of refraction.

        Parameters
        ----------
        from_node : :class:`.Node`
            Node to trace from.

        to_node : :class:`.Node`
            Node to trace to.

        direction : str, optional
            Direction of ABCD matrix computation, default is 'x'. Note the
            ABCD matrix returned is dimension-independent for a space, thus
            this method will return the same result for both 'x' and 'y'.

        Returns
        -------
        out : :class:`numpy.matrix`
            The ABCD matrix for this space object.

        Raises
        ------
        Exception
            If either `from_node` or `to_node` are not in ``self.nodes.values()``
            or if `from_node` and `to_node` are both inputs or both outputs.
        """
        self._ABCD_prechecks(from_node, to_node)
        return np.matrix(
            [
                [1.0, self.L/self.nr],
                [0.0, 1.0]
            ]
        )

    def _fill_matrix(self, sim):
        I = np.eye(len(sim.homs), dtype=np.complex128)

        for freq in sim.frequencies.values():
            sim[(self,'a12',freq,freq)][:] = I
            sim[(self,'a21',freq,freq)][:] = I
