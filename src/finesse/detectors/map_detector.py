"""Single-frequency array of complex amplitudes detector."""

import logging
import numpy as np

from finesse.exceptions import FinesseException
from finesse.detectors.general import Detector
from finesse.detectors.workspace import DetectorWorkspace

LOGGER = logging.getLogger(__name__)


class MapOPDDetectorWorkspace(DetectorWorkspace):
    def __init__(self, owner, sim, map_object):
        needs_carrier = True
        needs_signal = False
        super().__init__(
            owner, sim, needs_carrier=needs_carrier, needs_signal=needs_signal
        )
        self.map_object = map_object
        self.x_slice = owner.x_slice
        self.y_slice = owner.y_slice
        self.set_output_fn(self.__output)

    @staticmethod
    def __output(ws):
        return ws.map_object.opd[ws.y_slice, ws.x_slice].copy()


class MapAmplitudeDetectorWorkspace(DetectorWorkspace):
    def __init__(self, owner, sim, map_object):
        needs_carrier = True
        needs_signal = False
        super().__init__(
            owner, sim, needs_carrier=needs_carrier, needs_signal=needs_signal
        )
        self.map_object = map_object
        self.x_slice = owner.x_slice
        self.y_slice = owner.y_slice
        self.set_output_fn(self.__output)

    @staticmethod
    def __output(ws):
        return ws.map_object.amplitude[ws.y_slice, ws.x_slice].copy()


def _check(map_object):
    if isinstance(map_object, str):
        parts = map_object.split(".")
        if len(parts) != 2:
            raise FinesseException(
                "The map_object should be a string, e.g. 'ITM.surface_map' to point to a map object on an element."
            )
        return parts
    else:
        raise FinesseException(
            "The map_object should be a string, e.g. 'ITM.surface_map' to point to a map object on an element."
        )


class MapOPDDetector(Detector):
    """Outputs the optical path difference of a Map object.

    Parameters
    ----------
    name : str
        The name of the detector.
    map_object : Map
        The Map object from which the optical path difference is derived. This should
        be a string of the form "element.map" attribute. e.g. "ITM.surface_map".
    x_slice : slice, optional
        The slice object to apply on the x-axis of the map. Default is None.
    y_slice : slice, optional
        The slice object to apply on the y-axis of the map. Default is None.

    Methods
    -------
    _get_workspace(sim)
        Creates and returns a workspace for the detector, updating the data type
        shape based on the map object's optical path difference.
    """

    def __init__(self, name, map_object: str, x_slice=None, y_slice=None):
        Detector.__init__(self, name, dtype=np.float64, label="")
        _check(map_object)
        self.map_object = map_object

        self.x_slice = x_slice
        self.y_slice = y_slice

    def _get_workspace(self, sim):
        _check(self.map_object)
        # Get the actual map object
        actual_map_object = sim.model.get(self.map_object)
        self._update_dtype_shape(
            actual_map_object.opd[self.y_slice, self.x_slice].squeeze().shape
        )
        return MapOPDDetectorWorkspace(self, sim, actual_map_object)


class MapAmplitudeDetector(Detector):
    """Outputs the amplitude of a Map object.

    Parameters
    ----------
    name : str
        The name of the detector.
    map_object : Map
        The Map object from which the optical path difference is derived. This should
        be a string of the form "element.map" attribute. e.g. "ITM.surface_map".
    x_slice : slice, optional
        The slice object to apply on the x-axis of the map. Default is None.
    y_slice : slice, optional
        The slice object to apply on the y-axis of the map. Default is None.

    Methods
    -------
    _get_workspace(sim)
        Creates and returns a workspace for the detector, updating the data type
        shape based on the map object's optical path difference.
    """

    def __init__(self, name, map_object: str):
        Detector.__init__(self, name, dtype=np.float64, label="")
        _check(map_object)
        self.map_object = map_object

    def _get_workspace(self, sim):
        _check(self.map_object)

        # Get the actual map object
        actual_map_object = sim.model.get(self.map_object)
        self._update_dtype_shape(
            actual_map_object.amplitude[self.y_slice, self.x_slice].squeeze().shape
        )
        return MapAmplitudeDetectorWorkspace(self, sim, actual_map_object)
