"""
Motion amplitude and phase detector.
"""

import logging

import numpy as np

from finesse.detectors.general import Detector
from finesse.components.matrixfill import DetectorWorkspace

LOGGER = logging.getLogger(__name__)


class MotionDetectorWorkspace(DetectorWorkspace):
    def __init__(self, owner, sims):
        super().__init__(owner, sims)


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

    def _get_workspace(self, sims):
        def output_fn(ws):
            for sim in ws.sims:
                if sim.is_audio:
                    return sim.get_DC_out(self._node, 0, 0) * sim.model._x_scale

        ws = MotionDetectorWorkspace(self, sims)
        ws.set_output_fn(output_fn)
        return ws
