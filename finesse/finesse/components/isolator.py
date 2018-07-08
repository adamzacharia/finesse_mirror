"""
Optical components performing directional suppression of beams.
"""

from .general import Connector
from scipy.special import j0, jn
import numpy as np


class Isolator(Connector):
    """
    A class representing an isolator optical component with a suppression
    factor.
    """
    def __init__(self, name, S):
        """
        Constructs a new `Isolator` with the specified properties.

        Parameters
        ----------
        name : str
            Name of newly created `Isolator` instance.

        S : float
            Power suppression in dB.
        """
        super().__init__(name)

        self.S = S

        # Here we register that fact this component will
        # want to have some nodes as well
        # the couplings between them
        # TODO: Output node
        self._register_opt_node_in (1)
        self._register_opt_node_out(1)
        self._register_opt_node_in (2)
        self._register_opt_node_out(2)

        self._register_node_coupling("a12", 1, 2)
        self._register_node_coupling("a21", 2, 1)

    @property
    def S(self):
        """Power suppression factor (in dB).

        :getter: Returns the power suppression factor.
        :setter: Sets the power suppression factor.
        """
        return self.__S

    @S.setter
    def S(self, value):
        self.__S = float(value)
        self.__suppression_factor = 10**(-value / 20)


    def _on_build(self, sim):
        self.__I = np.eye(len(self._model.homs), dtype=np.complex128)

    def _fill_matrix(self, sim):
        for freq in sim.frequencies.values():
            sim[(self, 'a12', freq, freq)][:] = self.__I[:]
            np.multiply(
                self.__suppression_factor,
                self.__I,
                out=sim[(self, 'a21', freq, freq)][:])
