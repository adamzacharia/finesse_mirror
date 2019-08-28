import numpy as np
import logging

LOGGER = logging.getLogger(__name__)

from finesse.detectors.general import Detector
from finesse.detectors.compute import ccd_output

class CCD(Detector):
    def __init__(self, name, node, xlim, ylim, npts, f=None, scale_to_waist=True):
        Detector.__init__(self, name, node, dtype=np.ndarray)
        self.f = f
        if not hasattr(xlim, "__getitem__"):
            xlim = [-xlim, xlim]
        if not hasattr(ylim, "__getitem__"):
            ylim = [-ylim, ylim]
        self.x = np.linspace(xlim[0], xlim[1], npts)
        self.y = np.linspace(ylim[0], ylim[1], npts)
        self._out = np.zeros((npts, npts), dtype=np.complex128)
        self.__nr = self._node.space.nr if self._node.space is not None else 1.0
        self.__do_waist_scale = scale_to_waist

    @property
    def is_waist_scaled(self):
        return self.__do_waist_scale

    def get_output(self, DC, AC):
        node_q_map = DC.model.last_trace
        qx, qy, _ = node_q_map[self._node]

        x = self.x
        y = self.y
        if self.__do_waist_scale:
            x *= qx.w0
            y *= qy.w0

        ccd_output(
            DC, self._node, DC.homs, qx.q, qy.q, self.__nr, DC.model.lambda0, x, y,
            out=self._out, f=self.f
        )

        return self._out
