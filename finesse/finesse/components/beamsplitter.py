"""
Optical components representing physical beamsplitters.
"""

import numpy as np
from .general import Connector

class Beamsplitter(Connector):
    """
    A class representing a beamsplitter optical component with
    associated properties such as reflectivity, tuning and
    angle of incidence.
    """
    def __init__(self, name, R=0.5, T=0.5, phi=0, alpha=0):
        """
        Parameters
        ----------
        name : str
            Name of newly created `Beamsplitter` instance.

        R : float, optional
            Reflectivity of the beamsplitter, default is 0.5.

        T : float, optional
            Transmittance of the beamsplitter, default is 0.5.

        phi : float, optional
            Tuning of the beamsplitter (in degrees), default is 0.0.

        alpha : float, optional
            Angle of incidence of the beamsplitter (in degrees), default is 0.0.
        """
        super().__init__(name)

        self.R = R
        self.T = T
        self.phi = phi
        self.alpha = alpha

        self._register_node(1, True)
        self._register_node(1, False)
        self._register_node(2, True)
        self._register_node(2, False)
        self._register_node(3, True)
        self._register_node(3, False)
        self._register_node(4, True)
        self._register_node(4, False)

        # reflections
        self._register_node_coupling('a12', 1, 2)
        self._register_node_coupling('a21', 2, 1)
        self._register_node_coupling('a34', 3, 4)
        self._register_node_coupling('a43', 4, 3)
        # transmissions
        self._register_node_coupling('a13', 1, 3)
        self._register_node_coupling('a24', 2, 4)
        self._register_node_coupling('a31', 3, 1)
        self._register_node_coupling('a42', 4, 2)

    @property
    def R(self):
        return self.__r*self.__r

    @R.setter
    def R(self, value):
        self.__r = np.sqrt(value)

    @property
    def T(self):
        return self.__t*self.__t

    @T.setter
    def T(self, value):
        self.__t = np.sqrt(value)
        self.__it = 1j * self.__t

    @property
    def alpha(self):
        return self.__alpha

    @alpha.setter
    def alpha(self, value):
        self.__alpha = value
        self.__cos_alpha = np.cos(value)

    @property
    def phi(self):
        return self.__phi

    @phi.setter
    def phi(self, value):
        self.__phi = value
        rad_phi = np.deg2rad(self.__phi)
        self.__tuning = np.exp(2j * rad_phi * self.__cos_alpha)
        self.__ctuning = self.__tuning.conj()

    # TODO: implement ABCD method

    def _on_build(self, sim):
        tmp = np.eye(len(sim.homs), dtype=np.complex128)
        self.K12 = tmp.copy()
        self.K21 = tmp.copy()
        self.K34 = tmp.copy()
        self.K43 = tmp.copy()
        self.K13 = tmp.copy()
        self.K24 = tmp.copy()
        self.K31 = tmp.copy()
        self.K42 = tmp.copy()

    def _fill_matrix(self, sim):
        for freq in sim.frequencies.values():
            np.multiply(
                self.__r * self.__tuning,
                self.K12,
                out=sim[
                    (self, 'a12', freq, freq)
                ][:]
            )
            np.multiply(
                self.__r * self.__tuning,
                self.K21,
                out=sim[
                    (self, 'a21', freq, freq)
                ][:]
            )
            np.multiply(
                self.__r * self.__ctuning,
                self.K34,
                out=sim[
                    (self, 'a34', freq, freq)
                ][:]
            )
            np.multiply(
                self.__r * self.__ctuning,
                self.K43,
                out=sim[
                    (self, 'a43', freq, freq)
                ][:]
            )
            np.multiply(
                self.__it,
                self.K13,
                out=sim[
                    (self, 'a13', freq, freq)
                ][:]
            )
            np.multiply(
                self.__it,
                self.K24,
                out=sim[
                    (self, 'a24', freq, freq)
                ][:]
            )
            np.multiply(
                self.__it,
                self.K31,
                out=sim[
                    (self, 'a31', freq, freq)
                ][:]
            )
            np.multiply(
                self.__it,
                self.K42,
                out=sim[
                    (self, 'a42', freq, freq)
                ][:]
            )
