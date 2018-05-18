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
    def __init__(self, name, comp, port, is_input):
        """
        Parameters
        ----------
        name : str
            Name of newly created :class:`Detector` instance.

        comp : :class:`finesse.components.general.Connector`
            Source component to connect to.

        port : int
            Index of `comp` port to read from.

        is_input : bool
            Whether to read from the input or output at `port`.
        """
        ModelElement.__init__(self, name)
        try:
            if is_input:
                self._node = comp.nodes["n{}i".format(port)]
            else:
                self._node = comp.nodes["n{}o".format(port)]
        except KeyError:
            print("Component {} has no port {}".format(comp, port))
            raise

    @abstractmethod
    def get_output(self, sim):
        """
        Calculates the output of the detector. Detectors should override this
        method with the relevant functions.

        Parameters
        ----------
        sim : :class:`finesse.model.Simulation`
            The simulation to probe.

        Returns
        -------
        np.complex128
            The detector output.
        """
