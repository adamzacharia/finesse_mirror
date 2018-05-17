"""
Laser-type optical components for producing beams.
"""

import numpy as np

from .general import Connector, FrequencyGenerator

class Laser(Connector, FrequencyGenerator):
    def __init__(self, name, P=1, f=0, phase=0):
        Connector.__init__(self, name)
        FrequencyGenerator.__init__(self)

        self._register_node(1, True)
        self._register_node(1, False)

        self._register_frequency(name + "_carrier", f)

        self.__P = P
        self.__phase = phase

    @property
    def P(self): return self.__P
    @P.setter
    def P(self, value): self.__P = value

    @property
    def phase(self): return self.__phase
    @phase.setter
    def phase(self, value): self.__phase = value

    @property
    def f(self): return self.__f.f
    @f.setter
    def f(self, value): self.__f.f = value

    def _on_build(self, sim):
        self.__f = self.getf(self.name + "_carrier")

    def _fill_rhs(self, sim):
        Ein = np.sqrt(2*self.P/self._model._EPSILON0_C) * np.exp(1j*self.phase)

        for i, hom in enumerate(sim.homs):
            sim.M().set_rhs(sim.field(self.nodes.n1o, self.__f.index, i), Ein)
