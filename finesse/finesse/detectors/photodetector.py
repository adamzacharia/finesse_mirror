"""
Computes the laser power in an interferometer output.
"""

from .general import Detector
import numpy as np


class Photodetector(Detector):
    """
    A class representing a photodetector which calculates the laser power
    and phase at an output.
    """
    def __init__(self, name, node, freqs=None, phases=None):
        """
        Constructs a new `PhotoDetector` instance with the specified
        properties.

        Parameters
        ----------
        name : str
            Name of newly created :class:`.Photodetector` instance.

        node : :class:`.Node`
            Node to read output from.

        freqs : [float], optional
            List of mixer demodulation frequencies (in Hz).

        phases : list[float], optional
            List of mixer demodulation phases (in Hz).
        """
        Detector.__init__(self, name, node)

        self.freqs = freqs
        self.phases = phases

    def get_output(self, sim):
        # TODO: User-defined photodetectors
        # TODO: implement correct hom index once they're in
        hom = 0     # self._model.homs["{}{}".format(self.n, self.m)]
        power = 0
        if self.freqs is None:
            # What did the original looping over fields do?
            for f1 in sim.frequencies.values():
                for f2 in sim.frequencies.values():
                    if f1.f != f2.f:
                        continue
                    outer = sim.out[sim.field(self._node, f1.index, hom)]
                    inner = sim.out[sim.field(self._node, f2.index, hom)]
                    power += outer * np.conj(inner)
                # TODO: Beam masks
            power *= self._model._EPSILON0_C / 2    # Watts
        else:
            num_demod = len(self.freqs)
            num_mixes, fmix = self.create_mix_table(num_demod)
            z = np.zeros(num_mixes)
            for mix_index in range(num_mixes):
                # TODO: Is self.freqs correct here?
                f_ref = sum(fmix[mix_index] * self.freqs)
                z[mix_index] = self.get_mixed_amplitude(mix_index, f_ref, sim)
            z_tmp = self.set_demodulation_phase(num_demod, z, fmix, num_mixes)
            power = self.get_demodulation_signal(num_demod, z_tmp)

        return power

    def create_mix_table(self, num_demod):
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

    def get_mixed_amplitude(self, mix_index, f_ref, sim):
        # TODO: Loop over fields?
        # TODO: Masking factor
        return self.get_amplitude_sum(mix_index, f_ref, 1, sim)

    def get_amplitude_sum(self, mix_index, f_ref, pd_factor, sim):
        # TODO: Handle homs
        hom = 0
        amplitude_sum = 0
        for f1 in sim.frequencies.values():
            for f2 in sim.frequencies.values():
                # TODO: check closeness?
                if np.abs(f1.f - f2.f) == f_ref:
                    # TODO: One signal, one carrier
                    factor = 1
                    if pd_factor != 0:
                        outer = sim.out[sim.field(self._node, f1.index, hom)]
                        inner = sim.out[sim.field(self._node, f2.index, hom)]
                        amplitude_sum += (outer * np.conj(inner)
                                          * factor * pd_factor)
                    # TODO: Beam masks
        return amplitude_sum

    def set_demodulation_phase(self, num_demod, z, fmix, num_mixes):
        phi = np.zeros(num_mixes)
        for demod_index in range(num_demod - 1):
            # TODO: max phase
            for mix_index in range(num_mixes):
                phi[mix_index] -= (self.phases[demod_index]
                                   * fmix[mix_index][demod_index])
        z_tmp = 0
        for mix_index in range(num_mixes):
            z_tmp += z[mix_index] * np.exp(-1j * phi[mix_index])
        return z_tmp

    def get_demodulation_signal(self, num_demod, demod_amplitude):
        # TODO: max phase
        z = (np.real(demod_amplitude) * np.cos(self.phases[num_demod - 1])
             + np.imag(demod_amplitude) * np.sin(self.phases[num_demod - 1]))
        z *= 0.5**(num_demod)
        # TODO: Transfer
        return z * self._model._EPSILON0_C / 2    # Watts
