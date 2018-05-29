"""
Top-level objects which specific detectors should inherit from.
"""

import numpy as np
import weakref

from abc import ABC, abstractmethod
from copy import copy
from collections import OrderedDict
from scipy.special import jn
from finesse import ModelElement
from finesse.components.node import Nodes, Node
from finesse.CMatrix import SubMatrixView
from finesse.freeze import canFreeze, Freezable
from finesse.utilities import check_name

class Detector(ABC, ModelElement):
    """
    Components that produce a numerical output should inherit this class. The
    simulation will then generate a dictionary of output values.
    """
    def __init__(self, name, node):
        """
        Constructs a new `Detector` instance (only called by sub-class
        constructors).

        Parameters
        ----------
        name : str
            Name of newly created :class:`Detector` instance.

        node : :class:`.Node`
            Node to read output from.
        """
        ModelElement.__init__(self, name)
        self._node = node

    @abstractmethod
    def get_output(self, sim):
        """
        Calculates the output of the detector. Detectors should override this
        method with the relevant functions.

        Parameters
        ----------
        sim : :class:`.Simulation`
            The simulation to probe.

        Returns
        -------
        np.complex128
            The detector output.
        """
