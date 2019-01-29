"""
Optical components performing directional suppression of beams.
"""

import numpy as np
from .general import CouplingType, Connector, InteractionType, NodeDirection, NodeType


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

        self._add_port("n1", NodeType.OPTICAL)
        self.n1._add_node('i', NodeDirection.INPUT)
        self.n1._add_node('o', NodeDirection.OUTPUT)

        self._add_port("n2", NodeType.OPTICAL)
        self.n2._add_node('i', NodeDirection.INPUT)
        self.n2._add_node('o', NodeDirection.OUTPUT)

        # optic to optic couplings
        self._register_node_coupling(self.n1.i, self.n2.o,
                                     coupling_type=CouplingType.OPTICAL_TO_OPTICAL,
                                     interaction_type= InteractionType.TRANSMISSION)
        self._register_node_coupling(self.n2.i, self.n1.o,
                                     coupling_type=CouplingType.OPTICAL_TO_OPTICAL,
                                     interaction_type= InteractionType.TRANSMISSION)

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
        con = list(self._registered_connections)
        for freq in sim.frequencies.values():
            sim[(self, con[0], freq, freq)][:] = self.__I[:]
            np.multiply(
                self.__suppression_factor,
                self.__I,
                out=sim[(self, con[1], freq, freq)][:])
