import numpy as np
import logging

LOGGER = logging.getLogger(__name__)

from finesse.detectors.general import Detector
from finesse.detectors.compute import ccd_output
from finesse.utilities.misc import find_nearest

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

        if self.__do_waist_scale:
            x = qx.w0 * self.x.copy()
            y = qy.w0 * self.y.copy()
        else:
            x = self.x
            y = self.y

        # TODO (sjr) should probably cache this rather than re-constructing
        #            this array with every call to get_output
        freqs = np.array([float(freq.f) for freq in DC.frequencies])

        ccd_output(
            DC, self._node, freqs, DC.homs, qx.q, qy.q, self.__nr, DC.model.lambda0, x, y,
            DC.model.phase_config.ZERO_TEM00_GOUY,
            out=self._out, f=self.f
        )
        # TODO (sjr) do proper scaling of sqrt(2) above (in masking factor of finesse 2)
        self._out /= np.sqrt(2)

        return self._out

    def at(self, x=None, y=None, magnitude=False):
        if x is None and y is None:
            return np.abs(self._out) if magnitude else self._out

        if x is None:
            nearest_idx = find_nearest(self.y, y, index=True)
            values = self._out[nearest_idx][:]
            return np.abs(values) if magnitude else values

        if y is None:
            nearest_idx = find_nearest(self.x, x, index=True)
            values = self._out[:,nearest_idx]
            return np.abs(values) if magnitude else values

        nearest_indices = find_nearest(self.x, x, index=True), find_nearest(self.y, y, index=True)
        values = self._out[nearest_indices]
        return np.abs(values) if magnitude else values
