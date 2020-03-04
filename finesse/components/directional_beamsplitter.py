"""
Optical components performing directional redirection of beams.
"""

import logging
import numpy as np

from finesse.components.general import Connector, InteractionType
from finesse.components.node import NodeDirection, NodeType


LOGGER = logging.getLogger(__name__)


class DirectionalBeamsplitter(Connector):
    """
    A class representing a directional beamsplitter optical component.
    """

    def __init__(self, name):
        """
        Constructs a new `DirectionalBeamsplitter` with the specified
        properties.

        Parameters
        ----------
        name : str
            Name of newly created `DirectionalBeamsplitter` instance.
        """
        super().__init__(name)

        self._add_port("p1", NodeType.OPTICAL)
        self.p1._add_node("i", NodeDirection.INPUT)
        self.p1._add_node("o", NodeDirection.OUTPUT)

        self._add_port("p2", NodeType.OPTICAL)
        self.p2._add_node("i", NodeDirection.INPUT)
        self.p2._add_node("o", NodeDirection.OUTPUT)

        self._add_port("p3", NodeType.OPTICAL)
        self.p3._add_node("i", NodeDirection.INPUT)
        self.p3._add_node("o", NodeDirection.OUTPUT)

        self._add_port("p4", NodeType.OPTICAL)
        self.p4._add_node("i", NodeDirection.INPUT)
        self.p4._add_node("o", NodeDirection.OUTPUT)

        # optic to optic couplings
        self._register_node_coupling(
            self.p1.i, self.p3.o, interaction_type=InteractionType.TRANSMISSION
        )
        self._register_node_coupling(
            self.p3.i, self.p4.o, interaction_type=InteractionType.TRANSMISSION
        )
        self._register_node_coupling(
            self.p4.i, self.p2.o, interaction_type=InteractionType.TRANSMISSION
        )
        self._register_node_coupling(
            self.p2.i, self.p1.o, interaction_type=InteractionType.TRANSMISSION
        )

    def _on_build(self, sim):
        self.__I = np.eye(sim.nhoms, dtype=np.complex128)

    def _fill_matrix(self, sim):
        for freq in sim.frequencies:
            with sim.component_edge_fill(self, "p1.i->p3.o", freq, freq) as mat:
                mat[:] = self.__I
            with sim.component_edge_fill(self, "p3.i->p4.o", freq, freq) as mat:
                mat[:] = self.__I
            with sim.component_edge_fill(self, "p4.i->p2.o", freq, freq) as mat:
                mat[:] = self.__I
            with sim.component_edge_fill(self, "p2.i->p1.o", freq, freq) as mat:
                mat[:] = self.__I
