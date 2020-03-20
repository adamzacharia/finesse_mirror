"""
Computes the laser power in an interferometer output or the power from an electrical signal.
"""

import logging
import numbers

import numpy as np

import finesse.detectors._pdtypes as pdtypes
from finesse.detectors.compute import (
    dc_pd_output,
    mixer_pd_output,
)
from finesse.detectors.general import Detector
from finesse.element import model_parameter, Rebuild

LOGGER = logging.getLogger(__name__)

# TODO: DOCUMENT!!! This is a *very* confusing set of calculations.
@model_parameter("f1", None, Rebuild.Frequencies)
@model_parameter("f2", None, Rebuild.Frequencies)
@model_parameter("f3", None, Rebuild.Frequencies)
@model_parameter("f4", None, Rebuild.Frequencies)
@model_parameter("f5", None, Rebuild.Frequencies)
@model_parameter("f6", None, Rebuild.Frequencies)
@model_parameter("f7", None, Rebuild.Frequencies)
@model_parameter("f8", None, Rebuild.Frequencies)
@model_parameter("f9", None, Rebuild.Frequencies)
@model_parameter("phase1", None, Rebuild.Frequencies)
@model_parameter("phase2", None, Rebuild.Frequencies)
@model_parameter("phase3", None, Rebuild.Frequencies)
@model_parameter("phase4", None, Rebuild.Frequencies)
@model_parameter("phase5", None, Rebuild.Frequencies)
@model_parameter("phase6", None, Rebuild.Frequencies)
@model_parameter("phase7", None, Rebuild.Frequencies)
@model_parameter("phase8", None, Rebuild.Frequencies)
@model_parameter("phase9", None, Rebuild.Frequencies)
class PowerDetector(Detector):
    """
    A class representing a power detector which calculates the laser power
    and phase at an output.
    """

    def __init__(self, name, node, freqs=None, phases=None):
        """
        Constructs a new `PowerDetector` instance with the specified
        properties.

        Parameters
        ----------
        name : str
            Name of newly created :class:`.PowerDetector` instance.

        node : :class:`.Node`
            Node to read output from.

        freqs : [float], optional
            List of mixer demodulation frequencies (in Hz).

        phases : list[float], optional
            List of mixer demodulation phases (in Hz).
        """
        if freqs is None:
            freqs = []
        if phases is None:
            phases = []

        if not freqs:
            self.__mode = "dc"
            dtype = np.float64
        elif len(phases) == len(freqs):
            self.__mode = "mixer"
            dtype = np.complex128
        elif len(phases) == len(freqs) - 1:
            self.__mode = "network"
            dtype = np.complex128
        else:
            raise ValueError("'phases' must be as long as or one less than 'freqs'")

        self._beats = None

        Detector.__init__(self, name, node, dtype=dtype, unit="W", label="Power")

        if len(freqs) > 9:
            LOGGER.warn("PowerDetector only supports up to 9 demodulations.")
            freqs = freqs[:9]
            phases = phases[:9]
        for i, f in enumerate(freqs):
            setattr(self, f"f{i+1}", f)
        for i, p in enumerate(phases):
            setattr(self, f"phase{i+1}", p)

    def get_output(self, DC, AC):
        dc_node_id = DC.node_id(self._node)
        if AC is not None:
            ac_node_id = AC.node_id(self._node)
        else:
            ac_node_id = 0
        if self.__mode == "dc":
            power = dc_pd_output(DC, dc_node_id, DC.homs_view, self.mask, self._beats)
        else:
            values, is_changing = self._eval_parameters()

            freqs = []
            phases = []
            for k, v in values.items():
                if v is None:
                    continue
                if k.startswith("f"):
                    freqs.append(v)
                elif k.startswith("phase"):
                    phases.append(v)

            max_phase_indices = []
            for phase_index, phase in enumerate(phases):
                if phase == "max":
                    phases[phase_index] = 0
                    max_phase_indices.append(phase_index)

            freqs = np.array(freqs, dtype=np.double)
            phases = np.radians(np.array(phases, dtype=np.double))
            max_phase_indices = np.array(max_phase_indices, dtype=np.int64)

            power = mixer_pd_output(
                DC,
                AC,
                dc_node_id,
                ac_node_id,
                DC.homs_view,
                self.mask,
                freqs,
                phases,
                max_phase_indices,
                self.__mode == "network",
                self._beats,
            )

        return self.dtype(power)


@model_parameter("f1", None, Rebuild.Frequencies)
@model_parameter("f2", None, Rebuild.Frequencies)
@model_parameter("f3", None, Rebuild.Frequencies)
@model_parameter("f4", None, Rebuild.Frequencies)
@model_parameter("f5", None, Rebuild.Frequencies)
@model_parameter("f6", None, Rebuild.Frequencies)
@model_parameter("f7", None, Rebuild.Frequencies)
@model_parameter("f8", None, Rebuild.Frequencies)
@model_parameter("f9", None, Rebuild.Frequencies)
@model_parameter("phase1", None, Rebuild.Frequencies)
@model_parameter("phase2", None, Rebuild.Frequencies)
@model_parameter("phase3", None, Rebuild.Frequencies)
@model_parameter("phase4", None, Rebuild.Frequencies)
@model_parameter("phase5", None, Rebuild.Frequencies)
@model_parameter("phase6", None, Rebuild.Frequencies)
@model_parameter("phase7", None, Rebuild.Frequencies)
@model_parameter("phase8", None, Rebuild.Frequencies)
@model_parameter("phase9", None, Rebuild.Frequencies)
class CustomPD(PowerDetector):
    """A custom power detector with beat coefficients describing
    the coupling of modes."""

    def __init__(self, name, node, beats, **kwargs):
        PowerDetector.__init__(self, name, node, **kwargs)

        if isinstance(beats, np.ndarray):
            self._beats = beats
            self._beats_dict = None
        elif isinstance(beats, dict):
            # the field _beats will be replaced by a np array once
            # construct beats is called (this happens automatically
            # when adding a CustomPD object to a model and / or
            # changing the maxtem value of the model)
            self._beats = None
            self._beats_dict = beats

    def construct_beats(self, maxtem=None):
        """Constructs, or re-constructs, the beat coefficients matrix
        based on the value of `maxtem`.

        The underlying generic beats dictionary passed during construction
        is used to generate the beat factor matrix. If a beats matrix was
        passed directly during construction of the CustomPD, then this
        method has no effect.

        Parameters
        ----------
        maxtem : int, optional
            The maximum TEM order to generate the beat coefficients up
            to. Defaults to `None` such that this value is taken from
            the model associated with this detector.
        """
        if self._beats_dict is None:
            return

        if maxtem is None:
            maxtem = self._model.maxtem

            if maxtem is None:
                return

        self._beats = np.zeros((1 + maxtem, 1 + maxtem, 1 + maxtem, 1 + maxtem))

        for (n1, m1, n2, m2), factor in self._beats_dict.items():
            if all(isinstance(k, numbers.Number) for k in (n1, m1, n2, m2)):
                self._beats[int(n1)][int(m1)][int(n2)][int(m2)] = factor
            else:
                if all(k == "x" for k in (m1, m2)) and all(
                    isinstance(k, numbers.Number) for k in (n1, n2)
                ):
                    n1 = int(n1)
                    n2 = int(n2)
                    if n1 > maxtem or n2 > maxtem:
                        continue

                    for i in range(maxtem):
                        self._beats[n1][i][n2][i] = factor
                        self._beats[n2][i][n1][i] = factor
                elif all(k == "x" for k in (n1, n2)) and all(
                    isinstance(k, numbers.Number) for k in (m1, m2)
                ):
                    m1 = int(m1)
                    m2 = int(m2)
                    if m1 > maxtem or m2 > maxtem:
                        continue

                    for i in range(maxtem):
                        self._beats[i][m1][i][m2] = factor
                        self._beats[i][m2][i][m1] = factor


@model_parameter("f1", None, Rebuild.Frequencies)
@model_parameter("f2", None, Rebuild.Frequencies)
@model_parameter("f3", None, Rebuild.Frequencies)
@model_parameter("f4", None, Rebuild.Frequencies)
@model_parameter("f5", None, Rebuild.Frequencies)
@model_parameter("f6", None, Rebuild.Frequencies)
@model_parameter("f7", None, Rebuild.Frequencies)
@model_parameter("f8", None, Rebuild.Frequencies)
@model_parameter("f9", None, Rebuild.Frequencies)
@model_parameter("phase1", None, Rebuild.Frequencies)
@model_parameter("phase2", None, Rebuild.Frequencies)
@model_parameter("phase3", None, Rebuild.Frequencies)
@model_parameter("phase4", None, Rebuild.Frequencies)
@model_parameter("phase5", None, Rebuild.Frequencies)
@model_parameter("phase6", None, Rebuild.Frequencies)
@model_parameter("phase7", None, Rebuild.Frequencies)
@model_parameter("phase8", None, Rebuild.Frequencies)
@model_parameter("phase9", None, Rebuild.Frequencies)
class SplitPD(CustomPD):
    def __init__(self, name, node, direction, **kwargs):
        if direction == "x":
            beats = pdtypes.XSPLIT
        else:
            beats = pdtypes.YSPLIT

        CustomPD.__init__(self, name, node, beats, **kwargs)

        self.__direction = direction
