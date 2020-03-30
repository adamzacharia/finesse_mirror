"""
Top-level objects which specific detectors should inherit from.
"""

from abc import ABC, abstractmethod

import numpy as np

from finesse import ModelElement
from finesse.components import Node
from finesse.utilities import make_modes, insert_modes


class Detector(ABC, ModelElement):
    """
    Components that produce a numerical output should inherit this class. The
    simulation will then generate a dictionary of output values.
    """

    def __init__(
        self, name, node=None, dtype=np.complex128, shape=None, unit="arb.", label=None
    ):
        """
        Constructs a new `Detector` instance (only called by sub-class
        constructors).

        Parameters
        ----------
        name : str
            Name of newly created :class:`Detector` instance.

        node : :class:`.Node`
            Node to read output from.

        dtype : type, optional
            The numpy datatype for which this output result will be stored in

        unit : str, optional
            A human readable unit for the output. E.g. W, m, m/rtHz
        """
        ModelElement.__init__(self, name)

        if node is not None and not isinstance(node, Node):
            msg = (
                "Expected argument 'node' to be None or of type Node but "
                f"got argument of type {type(node)}"
            )
            raise TypeError(msg)

        self._node = node
        self.__dtype = dtype
        if shape is None:
            shape = ()
        self.__dtype_shape = shape
        self.__unit = unit
        self.__label = label
        self._mask = np.zeros(0, dtype=(np.intc, 2))

    @property
    def dtype(self):
        return self.__dtype

    @property
    def dtype_shape(self):
        return self.__dtype_shape

    @property
    def unit(self):
        return self.__unit

    @property
    def label(self):
        return self.__label

    @property
    def mask(self):
        return self._mask

    @mask.setter
    def mask(self, value):
        self.select_mask(value)

    def select_mask(self, select, maxtem=None):
        if maxtem is None and not isinstance(select, str):
            if self.has_model:
                maxtem = self._model.maxtem

        self._mask = make_modes(select, maxtem)

    def add_to_mask(self, modes):
        """Add a specific higher order mode to the detectors' mask.

        Parameters
        ----------
        n : int
            Mode index in tangential plane.

        m : int
            Mode index in sagittal plane.
        """
        self._mask = insert_modes(self._mask, modes)

    @abstractmethod
    def get_output(self, DC, AC):
        """
        Calculates the output of the detector. Detectors should override this
        method with the relevant functions.

        Returns
        -------
        self.dtype
            The detectors output.
        """


class SymbolDetector(Detector):
    def __init__(self, name, symbol, dtype=np.complex128):
        Detector.__init__(self, name, None, dtype=dtype)
        self.symbol = symbol

    def get_output(self, *args):
        return self.dtype(self.symbol.eval())
