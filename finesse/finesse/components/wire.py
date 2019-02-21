"""
Wire-type objects representing electrical connections between components.
"""

import numpy as np

from finesse.components import Connector, NodeType
from .general import InteractionType


class Wire(Connector):
    """
    A class representing a wire between two electrical components in the
    interferometer configuration.
    """

    def __init__(self, portA, portB, name=None):
        """
        Constructs a new instance of `Wire` with the specified properties.

        .. note::

            Construction of `Wire` instances should not be done directly,
            they are generated automatically when calling :meth:`.Model.connect`
            or :meth:`.Model.chain`.

        Parameters
        ----------
        portA : :class:`.Port`
            Port to connect

        portB : :class:`.Port`
            Port to connect

        name : str
            Name of newly created :class:`.Wire` instance.
        """
        if portA.type != NodeType.ELECTRICAL:
            raise Exception("PortA argument is not an electrical port")
        if portB.type != NodeType.ELECTRICAL:
            raise Exception("PortB argument is not an electrical port")

        compA = portA.component.name
        compB = portB.component.name

        if name is None:
            name = "{}_{}__{}_{}".format(compA, portA.name, compB, portB.name)

        super().__init__(name)

        self._add_port('n1', NodeType.ELECTRICAL)
        self._add_port('n2', NodeType.ELECTRICAL)

        # From the wire's perspective the input and output
        # nodes are swapped around for its ports
        self.n1._add_node('i', None, portA.o)
        self.n1._add_node('o', None, portA.i)
        self.n2._add_node('i', None, portB.o)
        self.n2._add_node('o', None, portB.i)

        self._register_node_coupling(self.n1.i, self.n2.o)
        self._register_node_coupling(self.n2.i, self.n1.o)

    def _fill_matrix(self, sim, carrier=None):
        if not sim.is_audio:
            return
        I = np.eye(len(sim.homs), dtype=np.complex128)

        con1 = f"{self.n1.i.full_name}->{self.n2.o.full_name}"
        con2 = f"{self.n2.i.full_name}->{self.n1.o.full_name}"
        sim[(self, con1, None, None)][:] = I
        sim[(self, con2, None, None)][:] = I
