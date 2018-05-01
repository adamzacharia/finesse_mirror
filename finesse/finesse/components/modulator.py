from .general import Component

class Modulator(Component):
    def __init__(self, name, f, midx, order=1, mod_type="am", phase=0):
        super().__init__(name)

        if mod_type == "am" and order > 1:
            raise Exception("Amplitude modulation can only have order 1")
        self.__f = f
        self.frequencies = None
        self.frequency_diffs = None
        self.frequency_couplings = None
        self.midx = midx
        self.__order = order
        self.mod_type = mod_type

        # Here we register that fact this component will
        # want to have some nodes as well
        # the couplings between them
        self._registerNode('1i')
        self._registerNode('1o')
        self._registerNode('2i')
        self._registerNode('2o')

        self._registerNodeCoupling("a12", "1i", "2o")
        self._registerNodeCoupling("a21", "2i", "1o")

    def updateFrequencies(self, model=None):
        if model is None:
            model = self._model
        if self.frequencies is not None:
            for f in self.frequencies:
                model.remove(f)

        self.frequencies = []
        self.frequency_diffs = []
        # TODO: Clean this up
        for order in range(-self.order, self.order + 1):
            if order == 0:
                continue
            if order < 0:
                name = self.name + "_msb{}".format(-order)
            else:
                name = self.name + "_psb{}".format(order)
            self.frequency_diffs.append(Frequency(name, order * self.f, order))
        for freq in model.frequencies.values():
            # Only modulate 0th-order fields
            # TODO: is this the desired behaviour?
            if freq.order != 0:
                continue
            for order in range(-self.order, self.order + 1):
                if order == 0:
                    continue
                if order < 0:
                    name = self.name + "_{}_msb{}".format(freq.name, -order)
                else:
                    name = self.name + "_{}_psb{}".format(freq.name, order)
                f = freq.f + order * self.f
                self.frequencies.append(Frequency(name, f, np.abs(order)))

        for f in self.frequencies:
            model.add(f)

    def _onAdd(self, model):
        self.updateFrequencies(model)

    @property
    def f(self): return self.__f
    @f.setter
    def f(self, value):
        self.__f = float(value)
        self.updateFrequencies()

    @property
    def order(self): return self.__order
    @order.setter
    def order(self, value):
        self.__order = float(value)
        self.updateFrequencies()

    @property
    def phase(self): return self.__phase
    @phase.setter
    def phase(self, value): self.__phase = value

    def _initBuild(self, M):
        # super initBuild does some important stuff
        # so make sure we call it when overriding
        super()._initBuild(M)

        self.frequency_couplings = []
        # Get a list of all frequency pairs that this modulator couples
        for f_in in self._model.frequencies.values():
            for f_out in self._model.frequencies.values():
                df = f_out.f - f_in.f
                # Only modulate 0th-order fields
                # TODO: is this the desired behaviour?
                #if f_in.order != 0:
                #    continue
                for freq in self.frequency_diffs:
                    if df == freq.f:
                        self.frequency_couplings.append((f_in, f_out, freq.order))

        # And the same for each frequency coupling
        for f_in, f_out, _ in self.frequency_couplings:
            for name in self._registeredConnections:
                nio = self._registeredConnections[name] # (input, output)

                f_in_idx = list(self._model.frequencies.values()).index(f_in)
                f_out_idx = list(self._model.frequencies.values()).index(f_out)
                idx = nio[0].findex(f_in_idx)
                odx = nio[1].findex(f_out_idx)

                getattr(self, "_" + name).append(SubMatrixView(M, idx, odx,
                    "{}__{}__{}__{}".format(self.name, name, f_in_idx, f_out_idx)))

    def _fillMatrix(self, M):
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
