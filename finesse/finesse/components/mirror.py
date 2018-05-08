from .general import Connector
import numpy as np

class Mirror(Connector):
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

        self._register_node_coupling("a11", 1, 1)
        self._register_node_coupling("a22", 2, 2)
        self._register_node_coupling("a12", 1, 2)
        self._register_node_coupling("a21", 2, 1)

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
    
    def _on_build(self, sim):
        self.K11 = np.eye(len(sim.homs), dtype=np.complex128)
        self.K12 = np.eye(len(sim.homs), dtype=np.complex128)
        self.K21 = np.eye(len(sim.homs), dtype=np.complex128)
        self.K22 = np.eye(len(sim.homs), dtype=np.complex128)

    def _fill_matrix(self, sim):
        rad_phi = np.deg2rad(self.phi)
        
        for freq in sim.frequencies.values():
            # Is this using lots of memory reallocation when
            # multiplying numpy matrix then passing to function
            tuning  = np.exp( 2j * rad_phi)
            ctuning = tuning.conj()
            
            sim[(self,'a11',freq,freq)][:] = (self.__r * tuning)  * self.K11
            sim[(self,'a22',freq,freq)][:] = (self.__r * ctuning) * self.K22
            sim[(self,'a12',freq,freq)][:] = 1j * self.__t * self.K12
            sim[(self,'a21',freq,freq)][:] = 1j * self.__t * self.K21
