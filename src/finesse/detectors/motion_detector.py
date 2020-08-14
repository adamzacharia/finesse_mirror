"""
Motion amplitude and phase detector.
"""

import logging

import numpy as np

from finesse.detectors.general import Detector

LOGGER = logging.getLogger(__name__)


class MotionDetector(Detector):
    """Represents a motion detector which calculates the amplitude and phase of surface motion.

    Parameters
    ----------
    name : str
        Name of newly created motion detector.

    node : :class:`.Node`
        Node to read output from.
    """

    def __init__(self, name, node):
        Detector.__init__(self, name, node, dtype=np.complex128, label="Motion")

    def get_output(self, DC, AC):
        """Computes the output of the motion detector.

        Parameters
        ----------
        DC : :class:`.BaseSimulation`
            The DC simulation handle.

        AC : :class:`.BaseSimulation`
            The AC simulation handle.

        Returns
        -------
        out : np.complex128
            The complex field value at this motion detector.
        """
        if AC is None:
            return 0

        return AC.get_DC_out(self._node, 0, 0) * AC.model._x_scale
