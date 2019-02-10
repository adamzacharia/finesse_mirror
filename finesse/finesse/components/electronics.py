import numpy as np
import signal 
from .general import CouplingType, Connector, NodeDirection, NodeType

class SignalGenerator(Connector):
    def __init__(self, name, amplitude, phase):
        super().__init__(name)

        self.amplitude = amplitude
        self.phase = phase

        self._add_port("p1", NodeType.ELECTRICAL)
        self.p1._add_node('i', NodeDirection.INPUT)
        self.p1._add_node('o', NodeDirection.OUTPUT)

    def _fill_rhs(self, sim, carrier):
        if not sim.is_audio: return
            
        # Normal laser injection
        S = self.amplitude * np.exp(1j*np.deg2rad(self.phase))

        sim.M().set_rhs(sim.field(self.p1.o), S)


class Filter(Connector):
    def __init__(self, name, poles=[], zeros=[], k=1):
        super().__init__(name)

        self.poles = poles
        self.zeros = zeros
        self.k     = k

        self._add_port("p1", NodeType.ELECTRICAL)
        self.p1._add_node('i', NodeDirection.INPUT)
        self.p1._add_node('o', NodeDirection.OUTPUT)

        self._add_port("p2", NodeType.ELECTRICAL)
        self.p2._add_node('i', NodeDirection.INPUT)
        self.p2._add_node('o', NodeDirection.OUTPUT)

        self._register_node_coupling(self.p1.i, self.p2.o)
        self._register_node_coupling(self.p2.i, self.p1.o)

    def H(self, f):
        N = 1 # numerator
        D = 1 # denominator
        return self.k * N / D * self.__I

    def _on_build(self, sim):
        self.__I = np.eye(len(sim.homs), dtype=np.complex128)

    def _fill_matrix(self, sim, carrier=None):
        if sim.is_audio:
            for freq in sim.frequencies.values():
                sim[(self, 'p1.i->p2.o', None, None)][:] = self.H(sim.model.fsig) 
                sim[(self, 'p2.i->p1.o', None, None)][:] = self.H(sim.model.fsig)
