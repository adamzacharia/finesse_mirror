"""
Optical components performing directional suppression of beams.
"""

import numpy as np

from finesse.components.general import Connector, InteractionType
from finesse.components.node import NodeDirection, NodeType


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

        self._add_port("p1", NodeType.OPTICAL)
        self.p1._add_node('i', NodeDirection.INPUT)
        self.p1._add_node('o', NodeDirection.OUTPUT)

        self._add_port("p2", NodeType.OPTICAL)
        self.p2._add_node('i', NodeDirection.INPUT)
        self.p2._add_node('o', NodeDirection.OUTPUT)

        # optic to optic couplings
        self._register_node_coupling(self.p1.i, self.p2.o,
                                     interaction_type= InteractionType.TRANSMISSION)
        self._register_node_coupling(self.p2.i, self.p1.o,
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
        self.__I = np.eye(sim.homs.shape[0], dtype=np.complex128)

    def _fill_matrix(self, sim):
        con = list(self._registered_connections)
        for freq in sim.frequencies:
            sim[(self, con[0], freq, freq)][:] = self.__I[:]
            np.multiply(
                self.__suppression_factor,
                self.__I,
                out=sim[(self, con[1], freq, freq)][:])
