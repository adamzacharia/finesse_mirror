from .general import Component, FrequencyGenerator
import numpy as np

class Laser(Component, FrequencyGenerator):
    def __init__(self, name, P=1, f=0, phase=0):
        super().__init__(name)

        self._register_node(1, True)
        self._register_node(1, False)

        self._register_frequency(name + "_carrier", f)

        self.__P = P
        self.__phase = phase

    def _on_add(self, model):
        pass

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

        #print("My frequency: ", f.name, f.f, f.index, self.phase)

        # TODO: What's this doing here?
        # Ein = np.sqrt(2*self.P/self._model._epsilon0_c) * np.exp(1j*self.phase)
        Ein = np.sqrt(self.P) * np.exp(1j * self.phase)

        for hom in range(self._model.Nhoms):
            self._model._M.set_rhs(self.nodes.n1i.field(f.index, hom=hom), Ein)
