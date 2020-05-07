"""
Top-level objects which specific detectors should inherit from.
"""

from abc import ABC, abstractmethod

import numpy as np

from finesse import ModelElement
from finesse.components import Node
from finesse.utilities import make_modes, insert_modes


class Detector(ABC, ModelElement):
    """Abstract representation of a component that produces a numerical output.

    User detector classes should subclass this class. The simulation will then generate a dictionary
    of output values.

    Parameters
    ----------
    name : str
        Name of newly created detector.

    node : :class:`.Node`
        Node to read output from.

    dtype : type, optional
        The numpy datatype for which this output result will be stored in.

    unit : str, optional
        A human readable unit for the output. E.g. W, m, m/rtHz.
    """

    def __init__(
        self, name, node=None, dtype=np.complex128, shape=None, unit="arb.", label=None
    ):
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
    def needs_fields(self):
        """Flag indicating whether the detector requires light fields (i.e. solving
        of the interferometer matrix).
        """
        return True

    @property
    def node(self):
        """The node this detector observes.

        :getter: Returns the detected node.
        """
        return self._node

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
        """An array of HOMs to mask from the output. Any contributions from these
        modes will be zeroed when computing :meth:`.Detector.get_output`.

        :getter: Returns the array of masked indices.
        :setter: Sets the masked indices. See :meth:`.Detector.select_mask` for
                 the options available.
        """
        return self._mask

    @mask.setter
    def mask(self, value):
        self.select_mask(value)

    def select_mask(self, select, maxtem=None):
        """Select the HOM indices to include in the mask.

        Parameters
        ----------
        select : sequence, str, optional; default: None
            Identifier for the mode indices to generate. This can be:

            - An iterable of mode indices, where each element in the iterable must unpack to two
            integer convertible values.

            - A string identifying the type of modes to include, must be one of "even", "odd",
            "tangential" (or "x") or "sagittal" (or "y").

        maxtem : int, optional; default: None
            Optional maximum mode order, applicable only for when `select` is a string. This is
            ignored if `select` is not a string. If `select` is not a string and this is None then
            the models' :attr:`.Model.maxtem` value will be used.

        Examples
        --------

        See :func:`finesse.utilities.homs.make_modes`.
        """
        if maxtem is None and not isinstance(select, str):
            if self.has_model:
                maxtem = self._model.maxtem

        self._mask = make_modes(select, maxtem)

    def add_to_mask(self, modes):
        """Inserts the mode indices in `modes` into the :attr:`.Detector.mask` array
        at the correct (sorted) position(s).

        Parameters
        ----------
        modes : sequence, str
            A single mode index pair or an iterable of mode indices. Each
            element must unpack to two integer convertible values.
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
