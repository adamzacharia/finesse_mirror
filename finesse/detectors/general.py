"""
Top-level objects which specific detectors should inherit from.
"""

import numpy as np

from abc import ABC, abstractmethod
from scipy.special import jn
from finesse import ModelElement


class Detector(ABC, ModelElement):
    """
    Components that produce a numerical output should inherit this class. The
    simulation will then generate a dictionary of output values.
    """
    def __init__(self, name, node, dtype=np.complex128, unit='arb.'):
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
        self._node = node
        self.__dtype = dtype
        self.__unit = unit  

    @property
    def dtype(self): return self.__dtype
    
    @property
    def unit(self): return self.__unit

    @abstractmethod
    def get_output(self, model):
        """
        Calculates the output of the detector. Detectors should override this
        method with the relevant functions.

        Parameters
        ----------
        carrier : :class:`.Model`
            The model to gets simulation outputs from

        Returns
        -------
        np.complex128
            The detector output.
        """
        

