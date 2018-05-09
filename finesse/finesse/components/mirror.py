import numpy as np
from .general import Connector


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

    @property
    def Rc(self):
        """Returns the radius of curvature of the mirror
        in metres.

        Returns
        -------
        The radius of curvature, :math:`R_c`, of the mirror.

        Raises
        ------
        AttributeException
            If the radius of curvature of the mirror has not
            been previously set.
        """
        return self.__rc

    @Rc.setter
    def Rc(self, value):
        self.__rc = value

    def ABCD(self, from_port, to_port, direction='x'):
        r"""Computes and returns the ABCD matrix of the mirror. For transmission,
        i.e. when ``from_port != to_port``, this is given by,

        .. math::
            M_{t} = \begin{pmatrix}
                        1 & 0 \\
                        \frac{n_2 - n_1}{R_c} & 1
                \end{pmatrix},

        where :math:`n_2` and :math:`n_1` are the indices of refraction of the spaces
        connected to the mirror and :math:`R_c` is the radius of curvature of the mirror.

        For reflection, i.e. when ``from_port == to_port``, this is given by,

        .. math::
            M_{r} = \begin{pmatrix}
                        1 & 0 \\
                        -\frac{2n_1}{R_c} & 1
                    \end{pmatrix}.

        The sign of the radius is defined such that :math:`R_c` is negative if the centre of
        the sphere is located in the direction of propagation.

        Parameters
        ----------
        from_port : int
            Port number, uses the input node at this port.
        to_port : int
            Port number, uses the output node at this port.
        direction : str
            Direction of ABCD matrix computation.

        Returns
        -------
        The ABCD matrix (``np.matrix`` object) for the mirror.
        """
        raise NotImplementedError
        #if from_port == to_port:
        #    if from_port == 1:
        #        nr = self.node('1i').component.nr
        #    elif from_port == 2:
        #        nr = self.node('2i').component.nr
        #    else:
        #        raise ValueError("Port number out of range.")
        #    return np.matrix(
        #        [
        #            [1.0, 0.0],
        #            [0.0 if not hasattr(self, '__rc') else -2*nr/self.__rc, 1.0]
        #        ]
        #    )
        #if from_port == 1 and to_port == 2:
        #    nr1 = self.node('1i').component.nr
        #    nr2 = self.node('1o').component.nr
        #elif from_port == 2 and to_port == 1:
        #    nr1 = self.node('2i').component.nr
        #    nr2 = self.node('2o').component.nr
        #else:
        #    raise ValueError("Port number out of range.")
        #return np.matrix(
        #    [
        #        [1.0, 0.0],
        #        [0.0 if not hasattr(self, '__rc') else (nr2 - nr1)/self.__rc, 1.0]
        #    ]
        #)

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
