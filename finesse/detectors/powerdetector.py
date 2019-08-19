"""
Computes the laser power in an interferometer output or the power from an electrical signal.
"""

import numpy as np

from finesse.detectors.general import Detector

# TODO: DOCUMENT!!! This is a *very* confusing set of calculations.
class PowerDetector(Detector):
    """
    A class representing a power detector which calculates the laser power
    and phase at an output.
    """
    def __init__(self, name, node, freqs=[], phases=[]):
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
        if len(freqs) == 0:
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

        Detector.__init__(self, name, node, dtype=dtype, unit='W')

        # TODO: Make these private / have getter & setter?
        self.freqs = freqs
        self.phases = phases

    def get_output(self, carrier, signal):
        # TODO: User-defined photodetectors
        # TODO: implement correct hom index once they're in
        hom = 0     # self._model.homs["{}{}".format(self.n, self.m)]
        power = 0

        if self.__mode == "dc":
            # What did the original looping over fields do?
            for f1 in carrier.frequencies:
                for f2 in carrier.frequencies:
                    if f1.f != f2.f:
                        continue

                    #outer = carrier.out[carrier.field(self._node, f1.index, hom)]
                    #inner = carrier.out[carrier.field(self._node, f2.index, hom)]
                    outer = carrier.get_DC_out(self._node, f1.index, hom)
                    inner = carrier.get_DC_out(self._node, f2.index, hom)
                    power += outer * np.conj(inner)

                # TODO: Beam masks
            power = power.real * self._model._EPSILON0_C / 2    # Watts
        else:
            num_demod = len(self.freqs)
            num_mixes, fmix = self._create_mix_table(num_demod)
            z = np.zeros(num_mixes, dtype=np.complex128)
            for mix_index in range(num_mixes):
                # TODO: Is self.freqs correct here?
                f_ref = sum(fmix[mix_index] * self.freqs)
                z[mix_index] = self._get_mixed_amplitude(mix_index, f_ref, sim)
            z_tmp = self._set_demodulation_phase(num_demod, z, fmix, num_mixes)
            power = self._get_demodulation_signal(num_demod, z_tmp)

        return self.dtype(power)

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
        # TODO: Loop over fields?
        # TODO: Masking factor
        return self._get_amplitude_sum(mix_index, f_ref, 1, sim)

    def _get_amplitude_sum(self, mix_index, f_ref, pd_factor, sim):
        # TODO: Handle homs
        hom = 0
        amplitude_sum = 0
        for f1 in sim.frequencies.values():
            for f2 in sim.frequencies.values():
                # TODO: check closeness?
                if np.abs(f1.f - f2.f - f_ref) == 0:
                    # TODO: One signal, one carrier
                    factor = 1
                    if pd_factor != 0:
                        #outer = sim.out[sim.field(self._node, f1.index, hom)]
                        #inner = sim.out[sim.field(self._node, f2.index, hom)]
                        outer = sim.get_DC_out(self._node, f1.index, hom)
                        inner = sim.get_DC_out(self._node, f2.index, hom)
                        amplitude_sum += (outer * np.conj(inner)
                                          * factor * pd_factor)
                    # TODO: Beam masks
        return amplitude_sum

    def _set_demodulation_phase(self, num_demod, z, fmix, num_mixes):
        phi = np.zeros(num_mixes)
        for demod_index in range(num_demod - 1):
            z1 = 0
            z2 = 0
            # Max phase
            if (self.phases[demod_index] == "max"):
                for mix_index in range(num_mixes):
                    if fmix[mix_index][demod_index] < 0:
                        z1 += z[mix_index]
                    else:
                        z2 += z[mix_index]
                phi_max = 0.5 * (np.angle(z2) - np.angle(z1))
                self.phases[demod_index] = phi_max
                for mix_index in range(num_mixes):
                    phi[mix_index] -= phi_max * fmix[mix_index][demod_index]
            # User-defined phase
            else:
                for mix_index in range(num_mixes):
                    phi[mix_index] -= (self.phases[demod_index]
                                       * fmix[mix_index][demod_index])
        z_tmp = 0
        for mix_index in range(num_mixes):
            z_tmp += z[mix_index] * np.exp(1j * phi[mix_index])
        return z_tmp

    def _get_demodulation_signal(self, num_demod, demod_amp):
        z = demod_amp
        # Max phase
        if self.__mode == "network":
            pass
        elif (self.phases[-1] == "max"):
            z = np.abs(demod_amp)
        # User-defined phase
        else:
            z = (np.real(demod_amp) * np.cos(self.phases[num_demod - 1])
                 + np.imag(demod_amp) * np.sin(self.phases[num_demod - 1]))
        z *= 0.5**(num_demod - 1)
        # TODO: Transfer
        return z * self._model._EPSILON0_C / 2    # Watts
