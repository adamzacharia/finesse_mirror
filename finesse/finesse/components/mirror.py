from .general import Connector
import numpy as np


class Mirror(Connector):
    def __init__(self, name, R=0.5, T=0.5, phi=0):
        super().__init__(name)

        self.R = R
        self.T = T
        self.phi = phi

        # Here we register that fact this component will
        # want to have some nodes as well as
        # the couplings between them
        self._register_node(1, True)
        self._register_node(1, False)
        self._register_node(2, True)
        self._register_node(2, False)

        self._register_node_coupling("a11", 1, 1)
        self._register_node_coupling("a22", 2, 2)
        self._register_node_coupling("a12", 1, 2)
        self._register_node_coupling("a21", 2, 1)

    @property
    def R(self):
        return self.__r**2

    @R.setter
    def R(self, value):
        self.__r = np.sqrt(value)

    @property
    def T(self):
        return self.__t**2

    @T.setter
    def T(self, value):
        self.__t = np.sqrt(value)
        self.__it = 1j * self.__t

    @property
    def L(self):
        return 1 - self.__r**2 - self.__t**2

    @property
    def phi(self):
        return self.__phi

    @phi.setter
    def phi(self, value):
        self.__phi = value
        rad_phi = np.deg2rad(self.__phi)
        self.__tuning = np.exp(2j * rad_phi)
        self.__ctuning = self.__tuning.conj()

    def _on_build(self, sim):
        self.K11 = np.eye(len(sim.homs), dtype=np.complex128)
        self.K12 = np.eye(len(sim.homs), dtype=np.complex128)
        self.K21 = np.eye(len(sim.homs), dtype=np.complex128)
        self.K22 = np.eye(len(sim.homs), dtype=np.complex128)

    def _fill_matrix(self, sim):
        for freq in sim.frequencies.values():
            np.multiply(self.__r * self.__tuning, self.K11, out=sim[(self, 'a11', freq, freq)][:])
            np.multiply(self.__r * self.__ctuning, self.K22, out=sim[(self, 'a22', freq, freq)][:])
            np.multiply(self.__it, self.K12, out=sim[(self, 'a12', freq, freq)][:])
            np.multiply(self.__it, self.K21, out=sim[(self, 'a21', freq, freq)][:])
