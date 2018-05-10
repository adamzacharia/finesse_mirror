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
        self._register_node(1, False, compA.node(ToA))
        self._register_node(1, True,  compA.node(FromA))
        self._register_node(2, False, compB.node(ToB))
        self._register_node(2, True,  compB.node(FromB))

        self._register_node_coupling("a12", 1, 2) 
        self._register_node_coupling("a21", 2, 1)

    @property
    def L(self): return self.__L
    @L.setter
    def L(self, value): self.__L = value

    @property
    def nr(self): return self.__nr
    @nr.setter
    def nr(self, value): self.__nr = value
    def ABCD(self, from_node, to_node, model, direction='x'):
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
        from_node : finesse.components.node.Node
            Node to trace from.
        to_node : finesse.components.node.Node
            Node to trace to.
        model : finesse.model.Model
            Reference to the model the space has been added to.
        direction : str
            Direction of ABCD matrix computation.

        Returns
        -------
        The ABCD matrix (``np.matrix`` object) for this space object.
        """
        # TODO: move common checks below into, e.g., a super().ABCD()
        # function for Connector as they will be reused for (probably)
        # all optical components
        print(self.nodes.values())
        if from_node not in self.nodes.values():
            raise Exception("Node {} is not associated with space {}".format(
                from_node, self
            )) 
        if to_node not in self.nodes.values():
            raise Exception("Node {} is not associated with space {}".format(
                to_node, self
            ))
        if from_node.is_input and to_node.is_input:
            raise Exception("Cannot compute ABCD matrix when from_node and to_node are both input nodes.")
        if not from_node.is_input and not to_node.is_input:
            raise Exception("Cannot compute ABCD matrix when from_node and to_node are both output nodes.")
        # TODO: add check preventing ABCD computation for "reflection" at a space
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
