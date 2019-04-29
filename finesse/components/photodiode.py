"""
A components sub-module containing classes for detecting power at
a physical point in a configuration.
"""

from .general import Connector, NodeDirection, NodeType, Surface
import numpy as np

class Photodiode(Connector):
    def __init__(self, name, qeff=1):

        super().__init__(name)

        self.qeff = qeff
        self._add_port('n1', NodeType.OPTICAL)
        self.n1._add_node("i",  NodeDirection.INPUT)
        self.n1._add_node("o",  NodeDirection.OUTPUT)

        self._add_port('n2', NodeType.ELECTRICAL)
        self.n2._add_node("i",  NodeDirection.INPUT)
        self.n2._add_node("o",  NodeDirection.OUTPUT)

        self._register_node_coupling(self.n1.i, self.n2.o)
        self._register_node_coupling(self.n2.i, self.n1.o)

    def _on_build(self, sim):
        # Probably need to do some bullseye, QPD calculations/setup here
        # This vector should describe how all the HOM beat to produce a
        # photocurrent
        self.__I = np.eye(len(sim.homs) if sim.is_modal else 1, dtype=np.complex128)

    def _fill_matrix(self, sim, carrier=None):
        if sim.is_audio:
            assert(carrier is not None)
            for freq in sim.frequencies:
                # Get the carrier HOMs for this frequency
                E = carrier.out[carrier.field(self.n1.i, freq.carrier.index)]
                sim[(self, 'n1.i->n2.o', freq, None)][:] = E * self.qeff * self.__I

