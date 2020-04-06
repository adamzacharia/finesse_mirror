import enum

import numpy as np

from finesse.detectors.general import Detector


@enum.unique
class BeamProperty(enum.Enum):
    """Properties of a beam."""

    SIZE = 0
    WAISTSIZE = 1
    DISTANCE = 2
    RAYLEIGH = 3
    GOUY = 4
    DIVERGENCE = 5
    ROC = 6
    Q = 7


class BeamPropertyDetector(Detector):
    """Probe for detecting the properties of a beam at a given node.

    Constructs a new `BeamPropertyDetector` instance.

    Parameters
    ----------
    name : str
        Unique name of the detector.

    prop : str or :class:`BeamProperty`
        The property of the beam to detect.

    node : :class:`.OpticalNode`
        Node to read output from.

    direction : str, optional; default: 'x'
        Plane to detect in - 'x' for tangential, 'y' for sagittal.
    """

    def __init__(self, name, prop, node, direction="x"):
        if isinstance(prop, str):
            conv = {
                "w": BeamProperty.SIZE,
                "w0": BeamProperty.WAISTSIZE,
                "z": BeamProperty.DISTANCE,
                "zr": BeamProperty.RAYLEIGH,
                "gouy": BeamProperty.GOUY,
                "div": BeamProperty.DIVERGENCE,
                "Rc": BeamProperty.ROC,
                "q": BeamProperty.Q,
            }
            if prop.casefold() not in conv:
                raise ValueError(
                    f"Unrecognised property: {prop}, expected "
                    f"one of: {list(conv.keys())}"
                )
            prop = conv[prop.casefold()]

        if prop == BeamProperty.Q:
            dtype = np.complex128
            units = ""
        else:
            dtype = np.float64
            if prop == BeamProperty.GOUY or prop == BeamProperty.DIVERGENCE:
                units = "radians"
            else:
                units = "m"

        property_to_label = {
            BeamProperty.SIZE: "Beam size",
            BeamProperty.WAISTSIZE: "Beam waist-size",
            BeamProperty.DISTANCE: "Distance to beam waist",
            BeamProperty.RAYLEIGH: "Rayleigh range",
            BeamProperty.GOUY: "Gouy phase",
            BeamProperty.DIVERGENCE: "Divergence angle",
            BeamProperty.ROC: "Beam radius of curvature",
            BeamProperty.Q: "Beam parameter",
        }
        label = property_to_label[prop]

        Detector.__init__(self, name, node, dtype=dtype, unit=units, label=label)
        self.__prop = prop
        self.direction = direction

    @property
    def needs_fields(self):
        return False

    @property
    def detecting(self):
        """The property of the beam which is being detected.

        :getter: Returns the detected property (read-only).
        """
        return self.__prop

    def get_output(self, DC, AC):
        node_q_map = DC.model.last_trace
        qx, qy, _ = node_q_map[self._node]

        if self.direction == "x":
            q = qx
        else:
            q = qy

        if self.detecting == BeamProperty.SIZE:
            return q.w
        if self.detecting == BeamProperty.WAISTSIZE:
            return q.w0
        if self.detecting == BeamProperty.DISTANCE:
            return q.z
        if self.detecting == BeamProperty.RAYLEIGH:
            return q.zr
        if self.detecting == BeamProperty.GOUY:
            return q.gouy()
        if self.detecting == BeamProperty.DIVERGENCE:
            return q.divergence
        if self.detecting == BeamProperty.ROC:
            return q.Rc
        if self.detecting == BeamProperty.Q:
            return q
