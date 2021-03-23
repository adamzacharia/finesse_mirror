import numpy as np

from finesse.components import Cavity
from finesse.detectors.general import Detector
from finesse.detectors.compute.gaussian import (
    CPDetectorWorkspace,
    CPDetectorModeWorkspace,
    CavityProperty,
)
from finesse.utilities import refractive_index


# Map of cavity property keywords to enum fields.
CP_KEYWORDS = {
    "length": CavityProperty.LENGTH,
    "l": CavityProperty.LENGTH,
    "gouy": CavityProperty.RTGOUY,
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
    "r": CavityProperty.SOURCEROC,
    "tau": CavityProperty.TAU,
    "abcd": CavityProperty.ABCD,
}


class CavityPropertyDetector(Detector):
    """Probe for detecting the properties of a cavity.

    Parameters
    ----------
    name : str
        Name of newly created cavity property detector.

    cavity : str or :class:`.Cavity`
        The cavity to probe. If the name is provided then the
        :attr:`.CavityPropertyDetector.cavity` attribute will point
        to the corresponding :class:`.Cavity` object when adding
        this detector to a :class:`.Model` instance.

    prop : str or :class:`.CavityProperty`
        Property of the cavity to probe.

    direction : str, optional; default: 'x'
        Plane to detect in.

    q_as_bp : bool, optional; default: False
        If detecting q, should the detector output return :class:`.BeamParam`
        object instead of just a complex number.
    """

    def __init__(self, name, cavity, prop, direction="x", q_as_bp=False):
        if isinstance(prop, str):
            if prop.casefold() not in CP_KEYWORDS:
                raise ValueError(
                    f"Unrecognised property: {prop}, expected "
                    f"one of: {list(CP_KEYWORDS.keys())}"
                )
            prop = CP_KEYWORDS[prop.casefold()]

        units = ""
        if prop == CavityProperty.EIGENMODE:
            if q_as_bp:
                dtype = object
            else:
                dtype = np.complex128
        else:
            dtype = np.float64
            if prop == CavityProperty.RTGOUY:
                units = "degrees"
            elif prop == CavityProperty.TAU:
                units = "s"
            elif prop in (
                CavityProperty.FSR,
                CavityProperty.FWHM,
                CavityProperty.POLE,
                CavityProperty.MODESEP,
            ):
                units = "Hz"
            elif prop in (CavityProperty.LENGTH, CavityProperty.W, CavityProperty.W0,):
                units = "m"

        if prop == CavityProperty.ABCD:
            shape = (2, 2)
        else:
            shape = None

        property_to_label = {
            CavityProperty.LENGTH: "Cavity round-trip length",
            CavityProperty.RTGOUY: "Cavity round-trip Gouy phase",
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
            CavityProperty.SOURCEROC: "Wavefront RoC of cavity eigenmode",
            CavityProperty.TAU: "Cavity storage time",
            CavityProperty.ABCD: "Round-trip ABCD matrix",
        }
        label = property_to_label[prop]

        Detector.__init__(self, name, dtype=dtype, shape=shape, unit=units, label=label)
        self.__cavity = cavity
        self.__prop = prop
        self.direction = direction

        self.q_as_bp = q_as_bp

    @property
    def prop(self):
        return self.__prop

    @property
    def needs_fields(self):
        return False

    @property
    def needs_trace(self):
        return self.detecting in (
            CavityProperty.EIGENMODE,
            CavityProperty.W,
            CavityProperty.W0,
            CavityProperty.Z,
            CavityProperty.SOURCEROC,
        )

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
            raise RuntimeError(f"Bug encountered! No model associated with {self.name}")

        if not isinstance(self.cavity, Cavity):
            cavity = self._model.elements.get(self.cavity, None)
            if cavity is None or not isinstance(cavity, Cavity):
                raise ValueError(f"No cavity of name {self.cavity} in model.")

            self.__cavity = cavity

    def _get_workspace(self, sim):
        if self.needs_trace:
            ws = CPDetectorModeWorkspace(self, sim)
            ws.nr = refractive_index(self.cavity.source)
            ws.q_as_bp = self.q_as_bp
        else:
            ws = CPDetectorWorkspace(self, sim)

        return ws
