"""
Photodiode quantum noise detector.
"""

import numpy as np
import scipy.constants as constants
from finesse.detectors.general import Detector
from finesse.detectors.workspace import DetectorWorkspace


class QuantumNoiseDetector(Detector):
    """Represents a quantum noise detector.

    This detector calculates the amplitude spectral density of the photocurrent noise of a DC or
    demodulated photodiode output.

    Parameters
    ----------
    name : str
        Name of newly created quantum noise detector.

    node : :class:`.Node`
        Node to read output from.

    freqs : list of float or :class:`.Frequency`, optional
        List of mixer demodulation frequencies (in Hz).

    phases : list of float, optional
        List of mixer demodulation phases (in Hz).

    shot_only : bool, optional
        If True, detect only vacuum noise contributions.
    """

    def __init__(self, name, node, freqs=None, phases=None, shot_only=False):
        if freqs is None:
            freqs = []
        if phases is None:
            phases = []

        Detector.__init__(self, name, node, dtype=np.float64, unit="W")

        if len(freqs) == 0:
            self.__mode = "dc"
        elif len(phases) == len(freqs):
            self.__mode = "mixer"
        else:
            raise ValueError("'phases' must be as long as 'freqs'.")
        # TODO: Make these private / have getter & setter?
        # for i, f in enumerate(freqs):
        #     if isinstance(f, Frequency):
        #         pass
        #     elif isinstance(f, SourceFrequency):
        #         f = Frequency.from_source(f)
        #     else:
        #         f = SourceFrequency(self.name + "_carrier", f)
        #         f = Frequency.from_source(f)
        #     freqs[i] = f
        self.freqs = np.array(freqs)
        self.phases = np.array(phases)
        self.shot_only = shot_only
        self._wants_rhs = True

    def _get_workspace(self, sims):
        ws = DetectorWorkspace(self, sims)
        ws.set_output_fn(self.get_output)
        return ws

    def get_output(self, ws):
        """Computes the output of the quantum noise detector.

        Parameters
        ----------
        sim : :class:`.Simulation`
            The simulation object to probe.

        carrier : :class:`.Simulation`, optional
            The associated carrier object, if this is an audio
            simulation.

        Returns
        -------
        np.complex128
            The output of this `QuantumNoiseDetector`.
        """
        s = None
        for s in ws.sims:
            if s.is_audio:
                sim = s
        if s is None:
            return 0

        carrier = sim.DC

        self.__fill_demod_f_table(sim, carrier)
        self.__fill_carrier_qnoise_contributions(sim, carrier)

        rtn = 0
        if not self.shot_only:
            # Fill the selection vector s
            # This contains non-zero elements only at the indices where we will
            # be measuring quantum noise from (i.e. at this detector's node)
            self.__fill_qnoised_selection_vector(sim, carrier)

            # Compute the weighting vector w = M^-1^T s
            # This describes how quantum noise at each node in the system
            # couples to the detector
            for i in range(len(self.s)):
                sim.M().set_rhs(i, self.s[i], self.name)
            w = -1 * np.asarray(
                sim.M().solve(transpose=True, conjugate=True, rhs_key=self.name)
            )

            # Apply the quantum noise input matrix to the weighting vector
            Mq = sim.M().get_rhs_view("quantum_noise")
            v = Mq * w

            # And finally solve the matrix with the now correct quantum noise
            # inputs
            for i in range(len(v)):
                sim.M().set_rhs(i, v[i], self.name)
            v = -1 * np.asarray(sim.M().solve(rhs_key=self.name))

            rtn = np.sum(v * np.conj(self.s)).real

        # Now we must loop over the contributions from the demodulation for
        # frequencies that are not signal sidebands, i.e. we pick up pure
        # vacuum noise and demodulate that into our signal.
        for el in self.demod_vac_contri.values():
            if len(el["c_idx"]) > 1:
                for j in range(max(sim.nhoms, 1)):
                    val = 0
                    for k in el["c_idx"]:
                        val += (
                            carrier.out[carrier.field(self._node, k, j)]
                        ).conjugate() * np.exp(
                            1j * np.deg2rad(self.demod_phi[el["phi_idx"][j]])
                        )
                    if not self.shot_only:
                        # TODO: why is this factor needed?
                        val *= np.sqrt(2)
                    rtn += abs(val) * (1 + el["f"] / sim.model.f0) ** 2
            else:
                val = 0
                for j in range(max(sim.nhoms, 1)):
                    # val += abs(carrier.out[carrier.field(self._node, el["c_idx"][0], j)])**2
                    val += abs(carrier.get_DC_out(self._node, el["c_idx"][0], j)) ** 2
                rtn += val * (1 + el["f"] / sim.model.f0)

        for f in self.freqs:
            # Compensate for demod 0.5 factor if demodulating a signal
            # frequency as this is what a network analyser would do.
            if np.isclose(f.value, sim.model.fsig.f.value):
                rtn *= 2

        return (
            sim.model._UNIT_VACUUM
            * rtn
            * constants.h
            * sim.model.f0
            * 0.25 ** len(self.freqs)
        ) ** 0.5

    def __fill_demod_f_table(self, sim, carrier):
        Nf = len(self.freqs)
        Ndm = 2 ** Nf
        self.demod_f = np.zeros((len(carrier.frequencies), Ndm))
        self.demod_phi = np.zeros(Ndm)

        for f in carrier.frequencies:
            self.demod_f[f.index][:] = f.f

        for j in range(Ndm):
            for k in range(Nf):
                # Use bit shifting here to determine whether we add a plus
                # or minus to the total frequency and phases
                if (j >> k) & 0x01:
                    self.demod_phi[j] += self.phases[k]
                    for f in carrier.frequencies:
                        self.demod_f[f.index][j] += self.freqs[k].value
                else:
                    self.demod_phi[j] -= self.phases[k]
                    for f in carrier.frequencies:
                        self.demod_f[f.index][j] -= self.freqs[k].value

    def __fill_carrier_qnoise_contributions(self, sim, carrier):
        Nf = len(self.freqs)
        Ndm = 2 ** Nf
        self.demod_f_sig = np.zeros((len(carrier.frequencies), Ndm), dtype=int)
        self.demod_vac_contri = {}

        # Check all frequencies to see if they match up to any signal
        # sidebands
        for car in carrier.frequencies:
            i = car.index
            for j in range(Ndm):
                self.demod_f_sig[i][j] = -1
                # Check frequencies against any existing signals, if we're not
                # only considering pure vacuum states
                if not self.shot_only:
                    for k, f in enumerate(sim.frequencies):
                        if self.demod_f[i][j] == f.f:
                            self.demod_f_sig[i][j] = k
                            break

                # If no signal frequency could be found then this is a pure
                # vacuum noise field so need to add it to the contribution list
                if self.demod_f_sig[i][j] == -1:
                    # Check if there are any other contributions listed already
                    # for this carrier
                    # TODO: remove direct comparison of floats
                    if self.demod_f[i][j] in self.demod_vac_contri:
                        # If we have already found another item with this
                        # carrier frequency then these noises are correlated
                        elt = self.demod_vac_contri[self.demod_f[i][j]]
                        elt["c_idx"].append(i)
                        elt["phi_idx"].append(j)
                    else:
                        elt = {
                            "c_idx": [i],
                            "phi_idx": [j],
                            "f": self.demod_f[i][j],
                        }
                        self.demod_vac_contri[self.demod_f[i][j]] = elt

    def __fill_qnoised_selection_vector(self, sim, carrier):
        # For each carrier field check if the corresponding demodulated
        # frequency is a signal sideband. If so, we need to include it in the
        # selection vector.
        neq = sim.M().num_equations
        self.s = np.zeros(neq, dtype=np.complex128)
        for j, fc in enumerate(carrier.frequencies):
            for k in range(2 ** len(self.freqs)):
                if self.demod_f_sig[j][k] >= 0:
                    # If this is a signal sideband frequency this is the
                    # product between the j'th carrier and this.
                    fs = sim.frequencies[self.demod_f_sig[j][k]]
                    if fs.audio_order > 0:
                        for i in range(max(sim.nhoms, 1)):
                            s_idx = sim.field(self._node, fs.index, i)
                            self.s[s_idx] += (
                                carrier.get_DC_out(self._node, fc.index, i)
                                * np.sqrt(2)
                                * np.exp(-1j * np.deg2rad(self.demod_phi[k]))
                            )
                    else:
                        for i in range(max(sim.nhoms, 1)):
                            s_idx = sim.field(self._node, fs.index, i)
                            self.s[s_idx] += np.conj(
                                carrier.get_DC_out(self._node, fc.index, i)
                                * np.sqrt(2)
                                * np.exp(-1j * np.deg2rad(self.demod_phi[k]))
                            )
