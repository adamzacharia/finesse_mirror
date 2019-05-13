"""
Contains the class :class:`.Nothing` which represents an empty/null
point in a configuration.
"""

from .general import Connector, CouplingType, InteractionType
from .node import NodeType, NodeDirection
import numpy as np

class Nothing(Connector):
    """
    An object representing an empty point in the interferometer
    configuration.

    `Nothing` is just some point in space that can be connected to.
    For example, you can use this to propagate a beam from some component out to
    some arbitrary point to make a measurement at. You can
    also use this to split spaces up, if you wanted to measure
    something inbetween two components. It can also be used
    to replace a component, for example if you want to remove
    a lens or a mirror in some beam path.
    """
    def __init__(self, name):
        """
        Constructs a new instance of `Nothing`.

        Parameters
        ----------
        name : str
            Name of this instance of `Nothing`.
        """
        super().__init__(name)

        # Here we register that fact this component will
        # want to have some ports and nodes as well as
        # the couplings between them
        self._add_port('n1', NodeType.OPTICAL) # front
        self._add_port('n2', NodeType.OPTICAL) # back
        # input and output optical fields at port 1 (Front face)
        self.n1._add_node("i", NodeDirection.INPUT)
        self.n1._add_node("o", NodeDirection.OUTPUT)
        # input and output optical fields at port 2 (Back face)
        self.n2._add_node("i", NodeDirection.INPUT)
        self.n2._add_node("o", NodeDirection.OUTPUT)
        # Optic to optic couplings
        self._register_node_coupling(self.n1.i, self.n2.o,
                                     interaction_type=InteractionType.TRANSMISSION)
        self._register_node_coupling(self.n2.i, self.n1.o,
                                     interaction_type=InteractionType.TRANSMISSION)

    def _on_build(self, sim):
        self.__I = np.eye(len(sim.homs) if sim.is_modal else 1, dtype=np.complex128)

    def _fill_matrix(self, sim, carrier=None):
        for freq in sim.frequencies:
            sim[(self, 'n1.i->n2.o', freq, freq)][:] = self.__I
            sim[(self, 'n2.i->n1.o', freq, freq)][:] = self.__I
