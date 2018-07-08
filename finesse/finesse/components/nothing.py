"""
Contains the class :class:`.Nothing` which represents an empty/null
point in a configuration.
"""

from .general import Connector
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
        # want to have some nodes as well as
        # the couplings between them
        self._register_opt_node_in (1)
        self._register_opt_node_out(1)
        self._register_opt_node_in (2)
        self._register_opt_node_out(2)

        self._register_node_coupling("a12", 1, 2)
        self._register_node_coupling("a21", 2, 1)

    def _fill_matrix(self, M):
        for freq in range(len(self._model.frequencies)):
            self._a12[freq][:] = 1
            self._a21[freq][:] = 1
