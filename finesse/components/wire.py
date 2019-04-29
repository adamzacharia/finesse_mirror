"""
Wire-type objects representing electrical connections between components.
"""

import numpy as np
import logging

from finesse.components import Connector, NodeType

LOGGER = logging.getLogger(__name__)


class Wire(Connector):
    """
    A class representing a wire between two electrical components in the
    interferometer configuration.
    """

    def __init__(self, name=None, portA=None, portB=None):
        """
        Constructs a new instance of `Wire` with the specified properties.

        Parameters
        ----------
        name : str, optional
            Name of newly created :class:`.Wire` instance.

        portA : :class:`.Port`, optional
            Port to connect

        portB : :class:`.Port`, optional
            Port to connect
        """
        if (portA is None) != (portB is None):
            LOGGER.warn("Can't construct a wire with only one port "
                        "connected, ignoring ports.")
            portA = None
            portB = None

        if portA is not None and portA.type != NodeType.ELECTRICAL:
            raise Exception("PortA argument is not an electrical port")
        if portB is not None and portB.type != NodeType.ELECTRICAL:
            raise Exception("PortB argument is not an electrical port")

        if name is None:
            if portA is not None and portB is not None:
                compA = portA.component.name
                compB = portB.component.name
                name = f"{compA}_{portA.name}__{compB}_{portB.name}"
            else:
                raise ValueError("Cannot create an unconnected wire without "
                                 "providing a name")

        super().__init__(name)

        self._add_port('n1', NodeType.ELECTRICAL)
        self._add_port('n2', NodeType.ELECTRICAL)

        if portA is not None and portB is not None:
            self.connect(portA, portB)

    def connect(self, portA, portB):
        """
        Sets the ports of this `Wire`.

        Parameters
        ----------
        portA : :class:`.Port`, optional
            Port to connect

        portB : :class:`.Port`, optional
            Port to connect
        """
        # From the Wire's perspective the input and output
        # nodes are swapped around for its ports
        self.n1._add_node('i', None, portA.o)
        self.n1._add_node('o', None, portA.i)
        self.n2._add_node('i', None, portB.o)
        self.n2._add_node('o', None, portB.i)

        self._register_node_coupling(
            self.n1.i,
            self.n2.o,
            forced_name=f'{self.name}.n1.i->{self.name}.n2.o')
        self._register_node_coupling(
            self.n2.i,
            self.n1.o,
            forced_name=f'{self.name}.n2.i->{self.name}.n1.o')

    def _fill_matrix(self, sim, carrier=None):
        if not sim.is_audio:
            return

        I = np.eye(len(sim.homs) if sim.is_modal else 1, dtype=np.complex128)
        sim[(self, "n1.i->n2.o", None, None)][:] = I
        sim[(self, "n2.i->n1.o", None, None)][:] = I
