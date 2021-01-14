#cython: boundscheck=False, wraparound=False, initializedcheck=False, profile=True

cimport numpy as np
import numpy as np

from finesse.cymath cimport complex_t
from finesse.cymath.complex cimport cabs, cexp, conj, creal, csqrt
from finesse.cymath.math cimport isfinite, float_eq, nmax, radians, sqrt, NAN
from finesse.detectors.workspace cimport (
    DetectorWorkspace,
    OutputFuncWrapper,
)
from finesse.simulations cimport BaseSimulation
from finesse.simulations.base cimport frequency_info_t

cdef extern from "constants.h":
    long double H_PLANCK
    double ROOT2

cdef class QND0Workspace(DetectorWorkspace):
    cdef:
        complex_t[::1] s
        complex_t[::1] v
        BaseSimulation DC
        BaseSimulation AC
        int dc_node_id
        int ac_node_id
        int neq

    def __init__(self, owner, sims):
        super().__init__(owner, sims)
        for sim in sims:
            if sim.is_audio:
                self.DC = sim.DC
                self.AC = sim

        self.dc_node_id = self.DC.node_id(owner._node)
        self.ac_node_id = self.AC.node_id(owner._node)

        self.neq = self.AC.M().num_equations
        self.s = np.zeros(self.neq, dtype=np.complex128)
        self.set_output_fn(qnd0_output)

    cpdef fill_selection_vector(self):
        cdef:
            Py_ssize_t i, j
            Py_ssize_t s_idx
            frequency_info_t fc, fs
            complex_t tmp

        for i in range(self.AC.num_frequencies):
            fs = self.AC.frequency_info[i]
            fc = self.DC.frequency_info[fs.audio_carrier_index]
            for j in range(nmax(self.AC.nhoms, 1)):
                s_idx = self.AC.field_fast(self.ac_node_id, fs.index, j)
                tmp = self.DC.get_DC_out_fast(self.dc_node_id, fc.index, j) * ROOT2
                if fs.audio_order > 0:
                    self.s[s_idx] = tmp
                else:
                    self.s[s_idx] = conj(tmp)

        for i in range(self.neq):
            self.AC.set_source_fast_2(i, self.s[i], self.owner.name)

    cpdef set_covariance_matrix(self, complex_t[::1] v, unicode name):
        # TODO: Should this be a copy?
        self.v = v

qnd0_output = OutputFuncWrapper.make_from_ptr(c_qnd0_output)
cdef c_qnd0_output(DetectorWorkspace self):
    cdef:
        QND0Workspace ws = self
        double rtn = 0
        double f0 = ws.AC.model_data.f0
        double unit_vacuum = ws.AC.model_data.UNIT_VACUUM
        double nf_factor = 0.25**1  # factor 0.25 per demodulation

    for i in range(ws.neq):
        rtn += creal(ws.v[i] * conj(ws.s[i]))

    # Compensate for demod 0.5 factor when demodulating a signal
    # frequency as this is what a network analyser would do.
    rtn *= 2

    return sqrt(
        unit_vacuum
        * rtn
        * H_PLANCK
        * f0
        * nf_factor
    )

cdef class QShot0Workspace(DetectorWorkspace):
    cdef:
        BaseSimulation DC
        BaseSimulation AC
        int Nf
        int dc_node_id
        long[:, ::1] demod_vac_contri
        double[::1] demod_f

    def __init__(self, owner, sims):
        super().__init__(owner, sims)
        for sim in sims:
            if sim.is_audio:
                self.DC = sim.DC
                self.AC = sim

        self.dc_node_id = self.DC.node_id(owner._node)
        self.set_output_fn(self.c_qnoised_output)

        # As we're only doing 1 demodulation, we have a maximum of 2 signal frequencies for each
        # carrier frequency, and each signal frequency can only have a maximum of 2 contributing
        # carrier frequencies
        self.Nf = 2 * self.DC.num_frequencies
        self.demod_vac_contri = np.empty((self.Nf, 2), dtype=np.int)
        self.demod_f = np.full(self.Nf, np.nan, dtype=np.float64)

    cdef fill_carrier_qnoise_contributions(self):
        cdef:
            Py_ssize_t i
            frequency_info_t f
            double freq
            double fsig = self.AC.model_data.fsig

        # Use NAN / -1 to signal empty entries
        self.demod_f[:] = NAN
        self.demod_vac_contri[:] = -1

        for i in range(self.DC.num_frequencies):
            f = self.DC.frequency_info[i]

            freq = f.f - fsig
            for j in range(self.Nf):
                if not isfinite(self.demod_f[j]):
                    self.demod_f[j] = freq
                    self.demod_vac_contri[j][0] = f.index
                    break
                elif float_eq(freq, self.demod_f[j]):
                    self.demod_vac_contri[j][1] = f.index
                    break

            freq = f.f + fsig
            for j in range(self.Nf):
                if not isfinite(self.demod_f[j]):
                    self.demod_f[j] = freq
                    self.demod_vac_contri[j][0] = f.index
                    break
                elif float_eq(freq, self.demod_f[j]):
                    self.demod_vac_contri[j][1] = f.index
                    break


    cdef object c_qnoised_output(self):
        cdef:
            Py_ssize_t i, j
            Py_ssize_t Nhom = max(self.AC.nhoms, 1)
            double rtn = 0
            double f
            double f0 = self.AC.model_data.f0
            double unit_vacuum = self.AC.model_data.UNIT_VACUUM
            double nf_factor = 0.25**1
            complex_t c1, c2

        self.fill_carrier_qnoise_contributions()

        # Pick up pure vacuum noise and demodulate that into our signal.
        for i in range(self.Nf):
            f = self.demod_f[i]
            if self.demod_vac_contri[i][0] == -1:
                break
            if self.demod_vac_contri[i][1] == -1:
                for j in range(Nhom):
                    c1 = self.DC.get_DC_out_fast(self.dc_node_id, self.demod_vac_contri[i][0], j)
                    rtn += cabs(c1)**2 * (1 + f / f0)
            else:
                for j in range(Nhom):
                    c1 = self.DC.get_DC_out_fast(self.dc_node_id, self.demod_vac_contri[i][0], j)
                    c2 = self.DC.get_DC_out_fast(self.dc_node_id, self.demod_vac_contri[i][1], j)
                    rtn += cabs(c1 + c2)**2 * (1 + f / f0)

        # Compensate for demod 0.5 factor when demodulating a signal
        # frequency as this is what a network analyser would do.
        rtn *= 2

        return sqrt(
            unit_vacuum
            * rtn
            * H_PLANCK
            * f0
            * nf_factor
        )

cdef class QuantumNoiseDetectorWorkspace(DetectorWorkspace):
    cdef:
        long[:, ::1] demod_f_sig
        double[:, ::1] demod_f
        double[::1] demod_phi
        complex_t[::1] s
        complex_t[::1] v
        dict demod_vac_contri
        BaseSimulation DC
        BaseSimulation AC
        int dc_node_id
        int ac_node_id
        int Nf
        int Ndm
        int neq

    def __init__(self, owner, sims):
        super().__init__(owner, sims)
        for sim in sims:
            if sim.is_audio:
                self.DC = sim.DC
                self.AC = sim

        self.dc_node_id = self.DC.node_id(owner._node)
        self.ac_node_id = self.AC.node_id(owner._node)

        self.Nf = len(owner.freqs)
        self.Ndm = 2 ** self.Nf
        self.neq = self.AC.M().num_equations

        self.demod_f = np.zeros((self.DC.num_frequencies, self.Ndm))
        self.demod_f_sig = np.zeros((self.DC.num_frequencies, self.Ndm), dtype=int)
        self.demod_phi = np.zeros(self.Ndm)
        self.s = np.zeros(self.neq, dtype=np.complex128)

        self.set_output_fn(self.c_qnoised_output)

    cpdef fill_selection_vector(self):
        self.demod_f[:] = 0
        self.demod_f_sig[:] = 0
        self.demod_phi[:] = 0
        self.s[:] = 0

        self.fill_demod_f_table()
        self.fill_carrier_qnoise_contributions()
        self.fill_qnoised_selection_vector()

        for i in range(self.neq):
            self.AC.set_source_fast_2(i, self.s[i], self.owner.name)

    cpdef set_covariance_matrix(QuantumNoiseDetectorWorkspace self, complex_t[::1] v):
        # TODO: Should this be a copy?
        self.v = v

    cdef void fill_demod_f_table(QuantumNoiseDetectorWorkspace self):
        cdef:
            frequency_info_t f
            Py_ssize_t i, j, k

        for i in range(self.DC.num_frequencies):
            f = self.DC.frequency_info[i]
            self.demod_f[f.index][:] = f.f

        for i in range(self.Ndm):
            for j in range(self.Nf):
                # Use bit shifting here to determine whether we add a plus
                # or minus to the total frequency and phases
                if (i >> j) & 0x01:
                    self.demod_phi[i] += self.owner.phases[j]
                    for k in range(self.DC.num_frequencies):
                        f = self.DC.frequency_info[k]
                        self.demod_f[f.index][i] += float(self.owner.freqs[j])
                else:
                    self.demod_phi[i] -= self.owner.phases[j]
                    for k in range(self.DC.num_frequencies):
                        f = self.DC.frequency_info[k]
                        self.demod_f[f.index][i] -= float(self.owner.freqs[j])

    cdef fill_carrier_qnoise_contributions(QuantumNoiseDetectorWorkspace self):
        cdef:
            Py_ssize_t i, j, k
            Py_ssize_t car_idx
            frequency_info_t f

        self.demod_vac_contri = {}

        # Check all frequencies to see if they match up to any signal
        # sidebands
        for i in range(self.DC.num_frequencies):
            car_idx = self.DC.frequency_info[i].index
            for j in range(self.Ndm):
                self.demod_f_sig[car_idx][j] = -1
                # Check frequencies against any existing signals, if we're not
                # only considering pure vacuum states
                if not self.owner.shot_only:
                    for k in range(self.AC.num_frequencies):
                        f = self.AC.frequency_info[k]
                        if float_eq(self.demod_f[car_idx][j], f.f):
                            self.demod_f_sig[car_idx][j] = k
                            break

                # If no signal frequency could be found then this is a pure
                # vacuum noise field so need to add it to the contribution list
                if self.demod_f_sig[car_idx][j] == -1:
                    # Check if there are any other contributions listed already
                    # for this carrier
                    # TODO: remove direct comparison of floats
                    if self.demod_f[car_idx][j] in self.demod_vac_contri:
                        # If we have already found another item with this
                        # carrier frequency then these noises are correlated
                        elt = self.demod_vac_contri[self.demod_f[car_idx][j]]
                        elt["c_idx"].append(car_idx)
                        elt["phi_idx"].append(j)
                    else:
                        elt = {
                            "c_idx": [car_idx],
                            "phi_idx": [j],
                            "f": self.demod_f[car_idx][j],
                        }
                        self.demod_vac_contri[self.demod_f[car_idx][j]] = elt

    cdef fill_qnoised_selection_vector(QuantumNoiseDetectorWorkspace self):
        cdef:
            Py_ssize_t i, j, k
            Py_ssize_t s_idx
            frequency_info_t fc, fs
        # For each carrier field check if the corresponding demodulated
        # frequency is a signal sideband. If so, we need to include it in the
        # selection vector.
        for j in range(self.DC.num_frequencies):
            fc = self.DC.frequency_info[j]
            for k in range(self.Ndm):
                if self.demod_f_sig[j][k] >= 0:
                    # If this is a signal sideband frequency this is the
                    # product between the j'th carrier and this.
                    fs = self.AC.frequency_info[self.demod_f_sig[j][k]]
                    if fs.audio_order > 0:
                        for i in range(nmax(self.AC.nhoms, 1)):
                            s_idx = self.AC.field_fast(self.ac_node_id, fs.index, i)
                            self.s[s_idx] += (
                                self.DC.get_DC_out_fast(self.dc_node_id, fc.index, i)
                                * ROOT2
                                * cexp(-1j * radians(self.demod_phi[k]))
                            )
                    else:
                        for i in range(nmax(self.AC.nhoms, 1)):
                            s_idx = self.AC.field_fast(self.ac_node_id, fs.index, i)
                            self.s[s_idx] += conj(
                                self.DC.get_DC_out_fast(self.dc_node_id, fc.index, i)
                                * ROOT2
                                * cexp(-1j * radians(self.demod_phi[k]))
                            )

    cdef c_qnoised_output(self):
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
        cdef:
            double rtn = 0
            double f0 = self.AC.model_data.f0
            double unit_vacuum = self.AC.model_data.UNIT_VACUUM
            double nf_factor = 0.25**self.Nf

        if not self.owner.shot_only:
            for i in range(self.neq):
                rtn += creal(self.v[i] * conj(self.s[i]))
            # print(rtn)

        # Now we must loop over the contributions from the demodulation for
        # frequencies that are not signal sidebands, i.e. we pick up pure
        # vacuum noise and demodulate that into our signal.
        for el in self.demod_vac_contri.values():
            if len(el["c_idx"]) > 1:
                for j in range(max(self.AC.nhoms, 1)):
                    val = 0
                    for k in el["c_idx"]:
                        val += (
                            self.DC.get_DC_out_fast(self.dc_node_id, k, j)
                        ).conjugate() * np.exp(
                            1j * np.deg2rad(self.demod_phi[el["phi_idx"][j]])
                        )
                    if not self.owner.shot_only:
                        # TODO: why is this factor needed?
                        val *= np.sqrt(2)
                    rtn += abs(val)**2 * (1 + el["f"] / f0)
            else:
                val = 0
                for j in range(max(self.AC.nhoms, 1)):
                    # val += abs(self.DC.out[self.DC.field(self._node, el["c_idx"][0], j)])**2
                    val += abs(self.DC.get_DC_out_fast(self.dc_node_id, el["c_idx"][0], j)) ** 2
                rtn += val * (1 + el["f"] / f0)

        for f in self.owner.freqs:
            # Compensate for demod 0.5 factor if demodulating a signal
            # frequency as this is what a network analyser would do.
            if np.isclose(float(f), float(self.AC.model.fsig.f)):
                rtn *= 2

        return (
            unit_vacuum
            * rtn
            * H_PLANCK
            * f0
            * nf_factor
        ) ** 0.5
