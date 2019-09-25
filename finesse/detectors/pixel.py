import numbers

import numpy as np
import logging

LOGGER = logging.getLogger(__name__)

from finesse.element import model_parameter, Rebuild

from finesse.detectors.general import Detector
from finesse.detectors.compute import ccd_output

@model_parameter('x', None, Rebuild.HOM & Rebuild.Frequencies)
@model_parameter('y', None, Rebuild.HOM & Rebuild.Frequencies)
class Pixel(Detector):
    """Detector to capture an image of the beam at a specified node."""
    def __init__(self,
        name, node,
        x=0, y=0,
        f=None,
        scale_to_waist=True
    ):
        """Constructs a new instance of `Pixel` with the specified properties.

        Parameters
        ----------
        name : str
            Name of the Pixel detector.

        node : :class:`.OpticalNode`
            Node to detect at.

        x : float
            The x co-ordinate of the pixel to measure. Defaults to `x = 0`.

        y : float
            The y co-ordinate of the pixel to measure. Defaults to `y = 0`.

        f : scalar or :class`.Parameter` or :class:`.ParameterRef`, optional
            Frequency of the field to detect. Defaults to `None` such that all
            fields are summed.

        scale_to_waist : bool, optional
            Flag determining whether to scale the x and y co-ordinates to the
            waist-size of the beam. Defaults to `True`.
        """
        if not isinstance(x, numbers.Number) or not isinstance(y, numbers.Number):
            raise TypeError("Both xlim and ylim must be single numbers when creating "
                            "a single pixel CCD.")

        Detector.__init__(self, name, node, dtype=np.complex128)
        self.f = f

        self.x = x
        self.y = y
        self.__out = np.zeros((1, 1), dtype=np.complex128)

        self.__nr = self._node.space.nr if self._node.space is not None else 1.0
        self.__do_waist_scale = scale_to_waist

    @property
    def is_waist_scaled(self):
        """Flag for whether the x and y co-ordinates have been scaled by the waist-size.

        :getter: Returns `True` if x and y have been scaled by the beam waist, `False` otherwise.
        """
        return self.__do_waist_scale

    def get_output(self, DC, AC):
        # TODO (sjr) need to do some caching here otherwise taking an image
        #            of the beam every data point is very slow
        node_q_map = DC.model.last_trace
        qx, qy, _ = node_q_map[self._node]

        if self.__do_waist_scale:
            x = qx.w0 * self.x
            y = qy.w0 * self.y
        else:
            x = self.x
            y = self.y

        # TODO (sjr) should probably cache this rather than re-constructing
        #            this array with every call to get_output
        freqs = np.array([float(freq.f) for freq in DC.frequencies])

        ccd_output(
            DC, self._node, freqs, DC.homs, qx.q, qy.q, self.__nr, DC.model.lambda0,
            np.array([x]), np.array([y]),
            DC.model.phase_config.ZERO_TEM00_GOUY,
            out=self.__out, f=self.f
        )
        # TODO (sjr) do proper scaling of sqrt(2) above (in masking factor of finesse 2)
        self.__out /= np.sqrt(2)

        return self.__out[0][0]
