#cython: boundscheck=False, wraparound=False, initializedcheck=False

cimport numpy as np
import numpy as np
import cython

from finesse.cmath.cmath cimport conj, creal, cimag, cexp, carg, cabs
from finesse.cmath.cmath cimport sqrt, sin, cos
from finesse.cmath cimport complex_t
from finesse.cmath cimport Math
from finesse.cmath cimport ComplexMath
from finesse.cmath cimport Gaussian
from finesse.cmath cimport HOM

from finesse.simulations cimport BaseSimulation
from finesse.simulations.base cimport frequency_info_t
from finesse.components.matrixfill cimport DetectorWorkspace, BaseCValues
from finesse.element cimport Parameter

cimport finesse.constants

from libc.math cimport isnan

ctypedef (double*, double*) ptr_tuple_2

cdef extern from "stdlib.h" nogil:
    void  free(void* ptr)
    void* malloc(size_t size)
    void* calloc(size_t num, size_t size)


cdef extern from "../../constants.h":
    double complex COMPLEX_0

cdef:
    double NAN = 0.0/0.0


cdef class PD1Values(BaseCValues):
    cdef public:
        double f
        double phase

    def __init__(self):
        cdef ptr_tuple_2 ptr = (&self.f, &self.phase)
        cdef tuple params = ("f","phase")
        self.setup(params, sizeof(ptr), <double**>&ptr)

cdef class PD1Workspace(DetectorWorkspace):
    cdef public:
        bint output_real
        BaseSimulation DC
        BaseSimulation AC
        int dc_node_id
        int ac_node_id
        int[:,::1] homs
        bint is_f_changing
        bint is_phase_changing
        bint is_audio_mixing
        complex_t S1
        PD1Values v

    def __init__(self, owner, sims):
        super().__init__(owner, sims, PD1Values())
        self.v = <PD1Values>self.values

@cython.boundscheck(False)
@cython.wraparound(False)
@cython.initializedcheck(False)
def pd1_output(DetectorWorkspace dws):
    cdef:
        PD1Workspace ws = <PD1Workspace> dws
        frequency_info_t f1, f2
        int i,j
        complex_t tmp, Aij = 0j

    ws.update_parameter_values()

    for i in range(ws.DC.num_frequencies):
        f1 = ws.DC.frequency_info[i]
        for j in range(ws.DC.num_frequencies):
            f2 = ws.DC.frequency_info[j]
            if f1.f - f2.f == ws.v.f:
                Aij += (ws.DC.get_DC_out_fast(ws.dc_node_id, f1.index) *
                    conj(ws.DC.get_DC_out_fast(ws.dc_node_id, f2.index)))

    if ws.v.phase:
        tmp = Aij*cexp(-1j * ws.v.phase * finesse.constants._DEG2RAD)
    else:
        tmp = Aij

    if ws.output_real:
        return tmp.real
    else:
        return tmp


cdef class PDWorkspace(DetectorWorkspace):
    cdef:
        public BaseSimulation DC
        public BaseSimulation AC
        public Py_ssize_t dc_node_id
        public Py_ssize_t ac_node_id
        public int[:, ::1] homs
        const int[:, ::1] mask
        bint mode_is_network
        double[:, :, :, ::1] beat_factors
        Py_ssize_t num_demod
        Py_ssize_t num_mixes
        double[:, ::1] fmix_view
        double EPSILON0_C
        complex_t[::1] zview

    def __init__(self,
                owner,
                sims,
                int N_demods,
                double EPSILON0_C,
                const int[:, ::1] mask,
                bint mode_is_network,
                beat_factors=None):

        super().__init__(owner, sims)
        self.EPSILON0_C = EPSILON0_C
        self.mask = mask
        self.mode_is_network = mode_is_network
        self.beat_factors = beat_factors
        # Computing values and allocating arrays that will be used throughout
        # the simulation output calculations
        self.num_demod = N_demods
        self.num_mixes = 1 + self.num_demod * (self.num_demod - 1) / 2
        self.fmix_view = np.ones((self.num_mixes, self.num_demod))
        self.zview = np.zeros(self.num_mixes, dtype=np.complex128)
        # TODO ddb - I think the mix table only needs to be made once
        # Might need to update if the demod frequencies change
        _create_mix_table(self.num_demod, self.fmix_view)

def mixer_pd_output(PDWorkspace ws,
                    double[::1] freqs,
                    double[::1] phases,
                    long long[::1] max_phase_indices
):
    cdef:
        Py_ssize_t mix_index
        double f_ref
        complex_t dm_amp
        complex_t power
        # Flag for whether this pd is computing purely a transfer function
        # TODO: Is this really needed, or just an artifact from the past?
        int transfer = 0

    for mix_index in range(ws.num_mixes):
        f_ref = _get_reference_freq(ws.num_demod, mix_index, ws.fmix_view, freqs)
        if ws.beat_factors is not None:
            ws.zview[mix_index] = compute_amplitude_beats(ws, &transfer, f_ref)
        else:
            ws.zview[mix_index] = compute_amplitude(ws, &transfer, f_ref)

    dm_amp = _set_demodulation_phase(
        ws.num_demod, ws.zview, ws.fmix_view, ws.num_mixes, phases, max_phase_indices
    )
    power = _get_demodulation_signal(
        ws.num_demod, dm_amp, phases, max_phase_indices, ws.EPSILON0_C, ws.mode_is_network, transfer
    )

    return power


cdef _create_mix_table(Py_ssize_t num_demod, double[:, ::1] fmix_view):
    cdef:
        int num_mixes = 1

        Py_ssize_t demod_index_outer, demod_index_inner, mix_permutation_index

        np.ndarray[double, ndim=1] fmix_tmp = np.ones(num_demod)
        double[::1] fmix_tmp_view = fmix_tmp

    for demod_index_outer in range(1, num_demod):
        for mix_permutation_index in range(demod_index_outer, 0, -1):
            num_mixes += 1
            fmix_tmp_view[mix_permutation_index - 1] *= -1

            for demod_index_inner in range(num_demod):
                fmix_view[num_mixes - 1][demod_index_inner] = fmix_tmp_view[demod_index_inner]


def dc_pd_output(PDWorkspace ws):
    cdef:
        complex_t power = COMPLEX_0
        int transfer = 0

    if ws.beat_factors is not None:
        power = compute_amplitude_beats(ws, &transfer)
    else:
        power = compute_amplitude(ws, &transfer)

    return power.real * ws.EPSILON0_C * 0.5


cdef double _get_reference_freq(
    Py_ssize_t num_demod,
    Py_ssize_t mix_index,
    double[:, ::1] fmix_view,
    double[::1] freqs
) nogil:
    cdef:
        double f_ref = 0.0
        Py_ssize_t demod_index

    for demod_index in range(num_demod):
        f_ref += fmix_view[mix_index][demod_index] * freqs[demod_index]

    return f_ref


cdef complex_t _set_demodulation_phase(
    Py_ssize_t num_demod,
    complex_t[::1] zview,
    double[:, ::1] fmix_view,
    Py_ssize_t num_mixes,
    double[::1] phases,
    long long[::1] max_phase_indices
) nogil:
    cdef:
        Py_ssize_t demod_index, mix_index
        complex_t demod_amp = COMPLEX_0

        complex_t z1, z2
        double phi_max

        double* phi = <double*> calloc(num_mixes, sizeof(double))

    for demod_index in range(num_demod - 1):
        z1 = COMPLEX_0
        z2 = COMPLEX_0
        # max phase
        if in_index_array(max_phase_indices, demod_index):
            for mix_index in range(num_mixes):
                if fmix_view[mix_index][demod_index] < 0.0:
                    z1 += zview[mix_index]
                else:
                    z2 += zview[mix_index]

            phi_max = 0.5 * (carg(z2) - carg(z1))
            phases[demod_index] = phi_max

            for mix_index in range(num_mixes):
                phi[mix_index] -= phi_max * fmix_view[mix_index][demod_index]
        # user defined phase
        else:
            for mix_index in range(num_mixes):
                phi[mix_index] -= (
                    phases[demod_index] * fmix_view[mix_index][demod_index]
                )

    for mix_index in range(num_mixes):
        demod_amp += ComplexMath.rotate(zview[mix_index], phi[mix_index])

    free(phi)

    return demod_amp


cdef complex_t _get_demodulation_signal(
    Py_ssize_t num_demod,
    complex_t demod_amp,
    double[::1] phases,
    long long[::1] max_phase_indices,
    double epsilon0_c,
    bint mode_is_network,
    int transfer
) nogil:
    cdef:
        complex_t z = demod_amp

    if not mode_is_network:
        if in_index_array(max_phase_indices, num_demod - 1):
            z = cabs(demod_amp)
        else:
            z = (
                creal(demod_amp) * cos(phases[num_demod - 1])
                + cimag(demod_amp) * sin(phases[num_demod - 1])
            )

    z *= 0.5**(num_demod - 1)

    if transfer == 2:
        z *= 2

    return z * epsilon0_c * 0.5


def ad_output(
    BaseSimulation DC, Py_ssize_t dc_node_id,
    const int[:, ::1] homs, object freq, int n, int m,
    const int[:, ::1] mask
):
    cdef:
        int ni, mi
        complex_t res = COMPLEX_0
        Py_ssize_t field_idx
        Py_ssize_t freq_idx = freq.index
        Py_ssize_t N = homs.shape[0]
        double epsilon0_c = DC.model._EPSILON0_C

    if DC.is_modal:
        if n == -1 and m == -1:
            for field_idx in range(N):
                ni = homs[field_idx][0]
                mi = homs[field_idx][1]

                if HOM.in_mask(ni, mi, mask):
                    continue

                res += DC.get_DC_out_fast(dc_node_id, freq_idx, field_idx)

        elif n == -1 and m != -1:
            for field_idx in range(N):
                if m == homs[field_idx][1]:
                    res += DC.get_DC_out_fast(dc_node_id, freq_idx, field_idx)

        elif n != -1 and m == -1:
            for field_idx in range(N):
                if n == homs[field_idx][0]:
                    res += DC.get_DC_out_fast(dc_node_id, freq_idx, field_idx)

        else:
            if HOM.in_mask(n, m, mask):
                return res

            field_idx = HOM.field_index(n, m, homs)
            if field_idx == N:
                raise ValueError(f"Mode {n}{m} is not being modelled! Unable to "
                                 "detect the amplitude of this mode.")

            res = DC.get_DC_out_fast(dc_node_id, freq_idx, field_idx)

    else:
        res = DC.get_DC_out_fast(dc_node_id, freq_idx, 0)

    if DC.is_audio and freq.audio_order < 0:
        res = conj(res)

    return sqrt(0.5 * epsilon0_c) * res


cdef complex_t compute_amplitude(
    PDWorkspace ws,
    int *transfer,
    double f_ref=NAN
):
    cdef:
        complex_t amplitude = COMPLEX_0

        Py_ssize_t field_idx
        Py_ssize_t N = ws.homs.shape[0]
        int n, m
        bint mixed = False

    if not isnan(f_ref):
        mixed = True

    for field_idx in range(N):
        n = ws.homs[field_idx][0]
        m = ws.homs[field_idx][1]

        if HOM.in_mask(n, m, ws.mask):
            continue

        amplitude += compute_mode_amplitude(
                ws.DC,
                ws.AC,
                ws.dc_node_id,
                ws.ac_node_id,
                field_idx,
                field_idx,
                transfer,
                f_ref,
                mixed
        )

    return amplitude


cdef complex_t compute_amplitude_beats(
    PDWorkspace ws,
    int *transfer,
    double f_ref=NAN
):
    cdef:
        complex_t amplitude = COMPLEX_0

        Py_ssize_t N = ws.homs.shape[0]
        Py_ssize_t field_idx_outer, field_idx_inner
        int n1, m1, n2, m2
        double pd_factor
        bint mixed = False

    if ~isnan(f_ref):
        mixed = True

    for field_idx_outer in range(N):
        n1 = ws.homs[field_idx_outer][0]
        m1 = ws.homs[field_idx_outer][1]

        # TODO ddb : probably worth changing ws.mask to a list of included
        # mode indicies rather than checking all the time
        if HOM.in_mask(n1, m1, ws.mask):
            continue

        for field_idx_inner in range(N):
            n2 = ws.homs[field_idx_inner][0]
            m2 = ws.homs[field_idx_inner][1]

            pd_factor = ws.beat_factors [n1][m1][n2][m2]
            if pd_factor == 0.0:
                continue

            amplitude += compute_mode_amplitude(
                    ws.DC,
                    ws.AC,
                    ws.dc_node_id,
                    ws.ac_node_id,
                    field_idx_outer,
                    field_idx_inner,
                    transfer,
                    f_ref,
                    mixed
            ) * pd_factor

    return amplitude


cdef complex_t compute_mode_amplitude(
    BaseSimulation DC,
    BaseSimulation AC,
    Py_ssize_t dc_node_id,
    Py_ssize_t ac_node_id,
    Py_ssize_t field_idx_outer,
    Py_ssize_t field_idx_inner,
    int *transfer,
    double f_ref,
    bint mixed
) nogil:
    cdef:
        Py_ssize_t i, j

        complex_t inner, outer
        complex_t amplitude = COMPLEX_0

        frequency_info_t f1, f2

    for i in range(DC.num_frequencies):
        f1 = DC.frequency_info[i]
        outer = DC.get_DC_out_fast(dc_node_id, f1.index, field_idx_outer)
        for j in range(DC.num_frequencies):
            f2 = DC.frequency_info[j]
            if mixed:
                if not Math.float_eq(f1.f - f2.f, f_ref):
                    continue
            else:
                if not Math.float_eq(f1.f, f2.f):
                    continue

            transfer[0] |= 1
            inner = DC.get_DC_out_fast(dc_node_id, f2.index, field_idx_inner)
            amplitude += outer * conj(inner)

        if not mixed or AC is None:
            continue

        for j in range(AC.num_frequencies):
            f2 = AC.frequency_info[j]

            if not Math.float_eq(f1.f - f2.f, f_ref):
                continue

            transfer[0] |= 2

            inner = AC.get_DC_out_fast(ac_node_id, f2.index, field_idx_inner)

            if f2.audio_order < 0:
                amplitude += outer * inner
            else:
                amplitude += outer * conj(inner)

    if AC is not None and mixed:
        for i in range(AC.num_frequencies):
            f1 = AC.frequency_info[i]
            outer = AC.get_DC_out_fast(ac_node_id, f1.index, field_idx_outer)
            if f1.audio_order < 0:
                outer = conj(outer)
            for j in range(DC.num_frequencies):
                f2 = DC.frequency_info[j]

                if not Math.float_eq(f1.f - f2.f, f_ref):
                    continue

                transfer[0] |= 2

                inner = DC.get_DC_out_fast(dc_node_id, f2.index, field_idx_inner)

                amplitude += outer * conj(inner)

    return amplitude


cdef bint in_index_array(long long[::] indices, Py_ssize_t idx) nogil:
    cdef:
        Py_ssize_t i
        Py_ssize_t N = indices.shape[0]

    for i in range(N):
        if indices[i] == idx:
            return True

    return False
