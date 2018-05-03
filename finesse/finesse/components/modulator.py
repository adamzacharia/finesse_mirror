from .general import Component, FrequencyGenerator
from finesse.CMatrix import SubMatrixView
from scipy.special import jn
import numpy as np

class Modulator(Component, FrequencyGenerator):
    def __init__(self, name, f, midx, order=1, mod_type="am", phase=0):
        super().__init__(name)

        if mod_type == "am" and order > 1:
            raise Exception("Amplitude modulation can only have order 1")
        self.__f = f
        self.frequency_couplings = None
        self.midx = midx
        self.__order = order
        self.mod_type = mod_type

        # Here we register that fact this component will
        # want to have some nodes as well
        # the couplings between them
        self._register_node(1, True)
        self._register_node(1, False)
        self._register_node(2, True)
        self._register_node(2, False)

        self._register_node_coupling("a12", "1i", "2o")
        self._register_node_coupling("a21", "2i", "1o")

    def _on_add(self, model):
        for order in range(1, self.order + 1):
            self._register_frequency(self.name + str(order), self.f * order, order)

    @property
    def f(self): return self.__f
    @f.setter
    def f(self, value):
        self.__f = float(value)

    @property
    def order(self): return self.__order
    @order.setter
    def order(self, value):
        self.__order = float(value)
        self.update_frequencies()

    @property
    def phase(self): return self.__phase
    @phase.setter
    def phase(self, value): self.__phase = value

    def _init_build(self, _m):
        # super initBuild does some important stuff
        # so make sure we call it when overriding
        super()._init_build(_m)

        self.frequency_couplings = []
        frequency_diffs = []
        for order in range(-self.order, self.order+1):
            if order == 0:
                continue
            frequency_diffs.append((order*self.f, np.abs(order)))
        # Get a list of all frequency pairs that this modulator couples
        for f_in in self._model.frequencies.values():
            for f_out in self._model.frequencies.values():
                df = f_out.f - f_in.f
                for freq in frequency_diffs:
                    if df == freq[0]:
                        print("coupled " + f_in.name + " to " + f_out.name)
                        self.frequency_couplings.append((f_in, f_out, freq[1]))

        # And the same for each frequency coupling
        for f_in, f_out, _ in self.frequency_couplings:
            for name in self._registered_connections:
                nio = self._registered_connections[name] # (input, output)

                f_in_idx = list(self._model.frequencies.values()).index(f_in)
                f_out_idx = list(self._model.frequencies.values()).index(f_out)
                idx = nio[0].findex(f_in_idx)
                odx = nio[1].findex(f_out_idx)

                getattr(self, "_" + name).append(SubMatrixView(_m, idx, odx,
                    "{}__{}__{}__{}".format(self.name, name, f_in_idx, f_out_idx)))

    def _fill_matrix(self, _m):
        I = np.eye(len(self._model.homs), dtype=np.complex128)

        # TODO: Check these equations
        for freq in range(len(self._model.frequencies)):
            if self.mod_type == "am":
                self._a12[freq][:] = 1 - self.midx / 2 * I
                self._a21[freq][:] = 1 - self.midx / 2 * I
            elif self.mod_type == "pm":
                self._a12[freq][:] = 1 - (self.midx / 2)**2 * I
                self._a21[freq][:] = 1 - (self.midx / 2)**2 * I

        # TODO: Check these (negative orders?)
        for freq, coupling in enumerate(self.frequency_couplings):
            idx = freq + len(self._model.frequencies)
            order = coupling[2]
            if self.mod_type == "am":
                self._a12[idx][:] = self.midx / 4 * I
                self._a21[idx][:] = self.midx / 4 * I
            elif self.mod_type == "pm":
                factor = jn(order, self.midx)
                self._a12[idx][:] = 1j**order * factor * I
                self._a21[idx][:] = 1j**order * factor * I
