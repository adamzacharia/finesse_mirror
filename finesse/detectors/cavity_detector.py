import enum

import numpy as np

from finesse.components import Cavity
from finesse.components.matrixfill import DetectorWorkspace
from finesse.detectors.general import Detector


@enum.unique
class CavityProperty(enum.Enum):
    """Properties of a cavity."""

    LENGTH = 0
    GOUY = 1
    LOSS = 2
    FINESSE = 3
    FSR = 4
    FWHM = 5
    POLE = 6
    MODESEP = 7
    EIGENMODE = 8
    STABILITY = 9
    RESOLUTION = 10
    W = 11
    W0 = 12
    Z = 13
    ROC = 14


### TODO (sjr) This can all be Cythonised easily, will be done
###            when some time is spare
class CavityPropertyDetectorWorkspace(DetectorWorkspace):
    def __init__(self, owner, sims):
        super().__init__(owner, sims)


def _cp_detector_output(ws):
    if ws.detecting == CavityProperty.LENGTH:
        return ws.cavity.round_trip_length
    if ws.detecting == CavityProperty.LOSS:
        return ws.cavity.loss
    if ws.detecting == CavityProperty.FINESSE:
        return ws.cavity.finesse
    if ws.detecting == CavityProperty.FSR:
        return ws.cavity.FSR
    if ws.detecting == CavityProperty.FWHM:
        return ws.cavity.FWHM
    if ws.detecting == CavityProperty.POLE:
        return ws.cavity.pole
    if ws.detecting == CavityProperty.GOUY:
        if ws.direction == "x":
            return ws.cavity.round_trip_gouy_x
        return ws.cavity.round_trip_gouy_y
    if ws.detecting == CavityProperty.MODESEP:
        if ws.direction == "x":
            return ws.cavity.mode_separation_x
        return ws.cavity.mode_separation_y
    if ws.detecting == CavityProperty.EIGENMODE:
        if ws.direction == "x":
            return ws.cavity.qx
        return ws.cavity.qy
    if ws.detecting == CavityProperty.STABILITY:
        if ws.direction == "x":
            return ws.cavity.gx
        return ws.cavity.gy
    if ws.detecting == CavityProperty.RESOLUTION:
        if ws.direction == "x":
            return ws.cavity.Sx
        return ws.cavity.Sy

    if ws.detecting in (
        CavityProperty.W,
        CavityProperty.W0,
        CavityProperty.Z,
        CavityProperty.ROC,
    ):
        node_q_map = ws.sim.model.last_trace
        qx, qy, _ = node_q_map[ws.cavity.source]

        if ws.direction == "x":
            q = qx
        else:
            q = qy

        if ws.detecting == CavityProperty.W:
            return q.w
        if ws.detecting == CavityProperty.W0:
            return q.w0
        if ws.detecting == CavityProperty.Z:
            return q.z
        if ws.detecting == CavityProperty.ROC:
            return q.Rc


class CavityPropertyDetector(Detector):
    """Probe for detecting the properties of a cavity.

    Parameters
    ----------
    name : str
        Name of newly created cavity property detector.

    cavity : str
        Name of the cavity to probe.

    prop : str or :class:`CavityProperty`
        Property of the cavity to probe.

    direction : str, optional; default: 'x'
        Plane to detect in.
    """

    def __init__(self, name, cavity, prop, direction="x"):
        if isinstance(prop, str):
            conv = {
                "length": CavityProperty.LENGTH,
                "l": CavityProperty.LENGTH,
                "gouy": CavityProperty.GOUY,
                "loss": CavityProperty.LOSS,
                "finesse": CavityProperty.FINESSE,
                "fsr": CavityProperty.FSR,
                "fwhm": CavityProperty.FWHM,
                "pole": CavityProperty.POLE,
                "modesep": CavityProperty.MODESEP,
                "q": CavityProperty.EIGENMODE,
                "g": CavityProperty.STABILITY,
                "stability": CavityProperty.STABILITY,
                "s": CavityProperty.RESOLUTION,
                "resolution": CavityProperty.RESOLUTION,
                "w": CavityProperty.W,
                "w0": CavityProperty.W0,
                "z": CavityProperty.Z,
                "r": CavityProperty.ROC,
            }
            if prop.casefold() not in conv:
                raise ValueError(
                    f"Unrecognised property: {prop}, expected "
                    f"one of: {list(conv.keys())}"
                )
            prop = conv[prop.casefold()]

        units = ""
        if prop == CavityProperty.EIGENMODE:
            dtype = np.complex128
        else:
            dtype = np.float64
            if prop == CavityProperty.GOUY:
                units = "radians"
            elif prop in (
                CavityProperty.FSR,
                CavityProperty.FWHM,
                CavityProperty.POLE,
                CavityProperty.MODESEP,
            ):
                units = "Hz"
            elif prop in (CavityProperty.LENGTH, CavityProperty.W, CavityProperty.W0,):
                units = "m"

        property_to_label = {
            CavityProperty.LENGTH: "Cavity round-trip length",
            CavityProperty.GOUY: "Cavity round-trip Gouy phase",
            CavityProperty.LOSS: "Cavity loss",
            CavityProperty.FINESSE: "Cavity finesse",
            CavityProperty.FSR: "Cavity FSR",
            CavityProperty.FWHM: "Cavity FWHM",
            CavityProperty.POLE: "Cavity pole frequency",
            CavityProperty.MODESEP: "Cavity mode separation frequency",
            CavityProperty.EIGENMODE: "Cavity eigenmode",
            CavityProperty.STABILITY: "Stability of cavity",
            CavityProperty.RESOLUTION: "Cavity resolution",
            CavityProperty.W: "Beam radius of cavity eigenmode",
            CavityProperty.W0: "Waist radius of cavity eigenmode",
            CavityProperty.Z: "Distance to waist of cavity eigenmode",
            CavityProperty.ROC: "Wavefront RoC of cavity eigenmode",
        }
        label = property_to_label[prop]

        Detector.__init__(self, name, dtype=dtype, unit=units, label=label)
        self.__cavity = cavity
        self.__prop = prop
        self.direction = direction

    @property
    def needs_fields(self):
        return False

    @property
    def detecting(self):
        """The property of the cavity which is being detected.

        :getter: Returns the detected property (read-only).
        """
        return self.__prop

    @property
    def cavity(self):
        """The cavity instance being probed."""
        return self.__cavity

    def _set_cavity(self):
        if not self.has_model:
            raise RuntimeError(f"BUG DETECTED! No model associated with {self.name}")

        cavity = self._model.elements.get(self.cavity, None)
        if cavity is None or not isinstance(cavity, Cavity):
            raise ValueError(f"No cavity of name {self.cavity} in model.")

        self.__cavity = cavity

    def _get_workspace(self, sims):
        ws = CavityPropertyDetectorWorkspace(self, sims)
        ws.cavity = self.cavity
        ws.detecting = self.detecting
        ws.direction = self.direction
        ws.sim = sims[0]

        ws.set_output_fn(_cp_detector_output)
        return ws
