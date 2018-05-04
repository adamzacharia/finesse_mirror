from .general import Component, FrequencyGenerator
import numpy as np

class Laser(Component, FrequencyGenerator):
    def __init__(self, name, P=1, f=0, phase=0):
        Component.__init__(self, name)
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

    def _fill_matrix(self, M):
        pass

    def _fill_rhs(self):
        f = self.getf(self.name + "_carrier")

        Ein = np.sqrt(2*self.P/self._model._EPSILON0_C) * np.exp(1j*self.phase)

        for hom in range(self._model.Nhoms):
            self._model._M.set_rhs(self.nodes.n1o.field(f.index, hom=hom), Ein)
