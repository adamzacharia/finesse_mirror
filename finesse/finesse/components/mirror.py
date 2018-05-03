from .general import Component
import numpy as np

class Mirror(Component):
    def __init__(self, name, R=0.5, T=0.5, phi=0):
        super().__init__(name)

        self.__r = np.sqrt(R)
        self.__t = np.sqrt(T)
        self.__phi = phi

        # Here we register that fact this component will
        # want to have some nodes as well as
        # the couplings between them
        self._register_node(1, True)
        self._register_node(1, False)
        self._register_node(2, True)
        self._register_node(2, False)

        self._register_node_coupling("a11", "1i", "1o")
        self._register_node_coupling("a22", "2i", "2o")
        self._register_node_coupling("a12", "1i", "2o")
        self._register_node_coupling("a21", "2i", "1o")

    @property
    def R(self): return self.__r**2
    @R.setter
    def R(self, value): self.__r = np.sqrt(value)

    @property
    def T(self): return self.__t**2
    @T.setter
    def T(self, value): self.__t = np.sqrt(value)

    @property
    def L(self): return 1 - self.__r**2 - self.__t**2

    @property
    def phi(self): return self.__phi
    @phi.setter
    def phi(self, value): self.__phi = value
    
    def _init_build(self, M):
        # super initBuild does some important stuff
        # so make sure we call it when overriding
        super()._init_build(M)
        self.K11 = np.eye(len(self._model.homs))
        self.K12 = np.eye(len(self._model.homs))
        self.K21 = np.eye(len(self._model.homs))
        self.K22 = np.eye(len(self._model.homs))

    def _fill_matrix(self, M):
        for freq in range(len(self._model.frequencies)):
            # Is this using lots of memory reallocation when
            # multiplying numpy matrix then passing to function
            tuning  = np.exp( 1j * self.phi)
            ctuning = tuning.conj()
            self._a11[freq][:] = (self.__r * tuning)  * self.K11
            self._a22[freq][:] = (self.__r * ctuning) * self.K22
            self._a12[freq][:] = 1j * self.__t * self.K12
            self._a21[freq][:] = 1j * self.__t * self.K21
