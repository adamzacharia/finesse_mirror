"""
Computes the laser power in an interferometer output or the power from an electrical signal.
"""

import logging
import numbers

import numpy as np

import finesse.detectors._pdtypes as pdtypes
from finesse.detectors.compute import (
    dc_pd_output,
    dc_custom_pd_output,
    mixer_pd_output,
    mixer_custom_pd_output,
)
from finesse.detectors.general import Detector
from finesse.element import model_parameter, Rebuild

LOGGER = logging.getLogger(__name__)

# TODO: DOCUMENT!!! This is a *very* confusing set of calculations.
@model_parameter("f0", None, Rebuild.Frequencies)
@model_parameter("f1", None, Rebuild.Frequencies)
@model_parameter("f2", None, Rebuild.Frequencies)
@model_parameter("f3", None, Rebuild.Frequencies)
@model_parameter("f4", None, Rebuild.Frequencies)
@model_parameter("f5", None, Rebuild.Frequencies)
@model_parameter("f6", None, Rebuild.Frequencies)
@model_parameter("f7", None, Rebuild.Frequencies)
@model_parameter("f8", None, Rebuild.Frequencies)
@model_parameter("f9", None, Rebuild.Frequencies)
@model_parameter("phase0", None, Rebuild.Frequencies)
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

        Detector.__init__(self, name, node, dtype=dtype, unit="W", label="Power")

        if len(freqs) > 10:
            LOGGER.warn("PowerDetector only supports up to 10 demodulations.")
            freqs = freqs[:10]
            phases = phases[:10]
        for i, f in enumerate(freqs):
            setattr(self, f"f{i}", f)
        for i, p in enumerate(phases):
            setattr(self, f"phase{i}", p)

    def get_output(self, DC, AC):
        dc_node_id = DC.node_id(self._node)
        if self.__mode == "dc":
            if isinstance(self, CustomPD):
                power = dc_custom_pd_output(
                    DC, dc_node_id, DC.homs, self.mask, self._beats
                )
            else:
                power = dc_pd_output(DC, dc_node_id, DC.homs, self.mask)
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
            max_phase_indices = np.array(max_phase_indices, dtype=np.uintp)

            # TODO (sjr) remove python code below once this is tested
            if isinstance(self, CustomPD):
                power = mixer_custom_pd_output(
                    DC,
                    dc_node_id,
                    DC.homs,
                    self.mask,
                    self._beats,
                    freqs,
                    phases,
                    max_phase_indices,
                    self.__mode == "network",
                )
            else:
                power = mixer_pd_output(
                    DC,
                    dc_node_id,
                    DC.homs,
                    self.mask,
                    freqs,
                    phases,
                    max_phase_indices,
                    self.__mode == "network",
                )

                """
                num_demod = len(freqs)
                num_mixes, fmix = self._create_mix_table(num_demod)
                z = np.zeros(num_mixes, dtype=np.complex128)
                for mix_index in range(num_mixes):
                    # TODO: Is self.freqs correct here?
                    f_ref = sum(fmix[mix_index] * freqs)
                    z[mix_index] = self._get_mixed_amplitude(mix_index, f_ref, DC)
                z_tmp = self._set_demodulation_phase(num_demod, z, fmix, num_mixes, phases)
                power = self._get_demodulation_signal(num_demod, z_tmp, phases)"""

        return self.dtype(power)

    """
    def _create_mix_table(self, num_demod):
        # TODO: Is the zeroth row/column important?
        num_mixes = 1
        total_num_mixes = int(num_demod * (num_demod - 1) / 2 + 1)
        fmix = np.ones((total_num_mixes, num_demod))
        fmix_tmp = np.ones(num_demod)
        for demod_index_outer in range(1, num_demod):
            for mix_permutation_index in range(demod_index_outer, 0, -1):
                num_mixes += 1
                fmix_tmp[mix_permutation_index - 1] *= -1
                fmix[num_mixes - 1][:] = fmix_tmp[:]
        return total_num_mixes, fmix

    def _get_mixed_amplitude(self, mix_index, f_ref, sim):
        amplitude = 0
        for hom, hom_idx in sim.model.mode_index_map.items():
            # TODO (sjr) check if hom is in mask and continue if so
            #            -> this should be done in Cython power.pyx
            #               extension now, using finesse.cmath.HOM.in_mask
            #               function to perform the check
            z = self._get_amplitude_sum(mix_index, f_ref, 1, sim, hom, hom_idx)
            amplitude += z
        return amplitude

    def _get_amplitude_sum(self, mix_index, f_ref, pd_factor, sim, hom, hom_idx):
        amplitude_sum = 0
        for f1 in sim.frequencies:
            for f2 in sim.frequencies:
                if np.isclose(f1.f - f2.f, f_ref) == 0:
                    # TODO: One signal, one carrier
                    factor = 1
                    # outer = sim.out[sim.field(self._node, f1.index, hom_idx)]
                    # inner = sim.out[sim.field(self._node, f2.index, hom_idx)]
                    outer = sim.get_DC_out(self._node, f1.index, hom_idx)
                    inner = sim.get_DC_out(self._node, f2.index, hom_idx)
                    amplitude_sum += outer * np.conj(inner) * factor * pd_factor
        return amplitude_sum

    def _set_demodulation_phase(self, num_demod, z, fmix, num_mixes, phases):
        phi = np.zeros(num_mixes)
        for demod_index in range(num_demod - 1):
            z1 = 0
            z2 = 0
            # Max phase
            if phases[demod_index] == "max":
                for mix_index in range(num_mixes):
                    if fmix[mix_index][demod_index] < 0:
                        z1 += z[mix_index]
                    else:
                        z2 += z[mix_index]
                phi_max = 0.5 * (np.angle(z2) - np.angle(z1))
                phases[demod_index] = phi_max
                for mix_index in range(num_mixes):
                    phi[mix_index] -= phi_max * fmix[mix_index][demod_index]
            # User-defined phase
            else:
                for mix_index in range(num_mixes):
                    phi[mix_index] -= phases[demod_index] * fmix[mix_index][demod_index]
        z_tmp = 0
        for mix_index in range(num_mixes):
            z_tmp += z[mix_index] * np.exp(1j * phi[mix_index])
        return z_tmp

    def _get_demodulation_signal(self, num_demod, demod_amp, phases):
        z = demod_amp
        # Max phase
        if self.__mode == "network":
            pass
        elif phases[-1] == "max":
            z = np.abs(demod_amp)
        # User-defined phase
        else:
            z = np.real(demod_amp) * np.cos(phases[num_demod - 1]) + np.imag(
                demod_amp
            ) * np.sin(phases[num_demod - 1])
        z *= 0.5 ** (num_demod - 1)
        # TODO: Transfer
        return z * self._model._EPSILON0_C / 2  # Watts"""


@model_parameter("f0", None, Rebuild.Frequencies)
@model_parameter("f1", None, Rebuild.Frequencies)
@model_parameter("f2", None, Rebuild.Frequencies)
@model_parameter("f3", None, Rebuild.Frequencies)
@model_parameter("f4", None, Rebuild.Frequencies)
@model_parameter("f5", None, Rebuild.Frequencies)
@model_parameter("f6", None, Rebuild.Frequencies)
@model_parameter("f7", None, Rebuild.Frequencies)
@model_parameter("f8", None, Rebuild.Frequencies)
@model_parameter("f9", None, Rebuild.Frequencies)
@model_parameter("phase0", None, Rebuild.Frequencies)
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


@model_parameter("f0", None, Rebuild.Frequencies)
@model_parameter("f1", None, Rebuild.Frequencies)
@model_parameter("f2", None, Rebuild.Frequencies)
@model_parameter("f3", None, Rebuild.Frequencies)
@model_parameter("f4", None, Rebuild.Frequencies)
@model_parameter("f5", None, Rebuild.Frequencies)
@model_parameter("f6", None, Rebuild.Frequencies)
@model_parameter("f7", None, Rebuild.Frequencies)
@model_parameter("f8", None, Rebuild.Frequencies)
@model_parameter("f9", None, Rebuild.Frequencies)
@model_parameter("phase0", None, Rebuild.Frequencies)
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
