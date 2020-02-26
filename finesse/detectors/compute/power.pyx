#cython: boundscheck=False, wraparound=False, initializedcheck=False

cimport numpy as np
import numpy as np

from finesse.cmath.cmath cimport conj, creal, cimag, cexp, carg, cabs
from finesse.cmath.cmath cimport sqrt, sin, cos
from finesse.cmath cimport complex_t
from finesse.cmath cimport Math
from finesse.cmath cimport ComplexMath
from finesse.cmath cimport Gaussian
from finesse.cmath cimport HOM

from finesse.simulations cimport BaseSimulation


cdef extern from "stdlib.h" nogil:
    void  free(void* ptr)
    void* malloc(size_t size)
    void* calloc(size_t num, size_t size)


cdef extern from "../../constants.h":
    double complex COMPLEX_0


def dc_pd_output(
    BaseSimulation sim, Py_ssize_t node_id,
    const int[:, ::1] homs, const int[:, ::1] mask
):
    cdef:
        complex_t power = COMPLEX_0
        double epsilon0_c = sim.model._EPSILON0_C

    power = compute_amplitude(sim, node_id, homs, mask)

    return creal(power) * epsilon0_c * 0.5


def dc_custom_pd_output(
    BaseSimulation sim, Py_ssize_t node_id,
    const int[:, ::1] homs, const int[:, ::1] mask,
    double[:, :, :, ::1] beat_factors
):
    cdef:
        complex_t power = COMPLEX_0
        double epsilon0_c = sim.model._EPSILON0_C

    power = compute_amplitude_beats(sim, node_id, homs, mask, beat_factors)

    return creal(power) * epsilon0_c * 0.5


def mixer_pd_output(
    BaseSimulation sim, Py_ssize_t node_id,
    const int[:, ::1] homs, const int[:, ::1] mask,
    double[::1] freqs, double[::1] phases,
    unsigned long long[::1] max_phase_indices,
    bint mode_is_network
):
    cdef:
        Py_ssize_t num_demod = freqs.shape[0]
        Py_ssize_t num_mixes = 1 + num_demod * (num_demod - 1) / 2

        # TODO (sjr) might be able to get away with malloc'ing a 2D C
        #            array to use here instead, probably overkill though
        #            as allocating via numpy here is likely fast enough
        np.ndarray[double, ndim=2] fmix = np.ones((num_mixes, num_demod))
        double[:, ::1] fmix_view = fmix

        np.ndarray[complex_t, ndim=1] z = np.zeros(num_mixes, dtype=np.complex128)
        complex_t[::1] zview = z

        Py_ssize_t mix_index
        double f_ref

        complex_t dm_amp

        complex_t power
        double epsilon0_c = sim.model._EPSILON0_C

    _create_mix_table(num_demod, fmix_view)

    for mix_index in range(num_mixes):
        f_ref = _get_reference_freq(num_demod, mix_index, fmix_view, freqs)

        zview[mix_index] = compute_amplitude(sim, node_id, homs, mask, f_ref)

    dm_amp = _set_demodulation_phase(
        num_demod, zview, fmix_view, num_mixes, phases, max_phase_indices
    )

    power = _get_demodulation_signal(
        num_demod, dm_amp, phases, max_phase_indices, epsilon0_c, mode_is_network
    )

    return power


def mixer_custom_pd_output(
    BaseSimulation sim, Py_ssize_t node_id,
    const int[:, ::1] homs, const int[:, ::1] mask,
    double[:, :, :, ::1] beat_factors,
    double[::1] freqs, double[::1] phases,
    unsigned long long[::1] max_phase_indices,
    bint mode_is_network
):
    # TODO (sjr) remove duplication between this and above function
    cdef:
        Py_ssize_t num_demod = freqs.shape[0]
        Py_ssize_t num_mixes = 1 + num_demod * (num_demod - 1) / 2

        # TODO (sjr) might be able to get away with malloc'ing a 2D C
        #            array to use here instead, probably overkill though
        #            as allocating via numpy here is likely fast enough
        np.ndarray[double, ndim=2] fmix = np.ones((num_mixes, num_demod))
        double[:, ::1] fmix_view = fmix

        np.ndarray[complex_t, ndim=1] z = np.zeros(num_mixes, dtype=np.complex128)
        complex_t[::1] zview = z

        Py_ssize_t mix_index
        double f_ref

        complex_t dm_amp

        complex_t power
        double epsilon0_c = sim.model._EPSILON0_C

    _create_mix_table(num_demod, fmix_view)

    for mix_index in range(num_mixes):
        f_ref = _get_reference_freq(num_demod, mix_index, fmix_view, freqs)

        zview[mix_index] = compute_amplitude_beats(sim, node_id, homs, mask, beat_factors, f_ref)

    dm_amp = _set_demodulation_phase(
        num_demod, zview, fmix_view, num_mixes, phases, max_phase_indices
    )
    power = _get_demodulation_signal(
        num_demod, dm_amp, phases, max_phase_indices, epsilon0_c, mode_is_network
    )

    return power

cdef _create_mix_table(Py_ssize_t num_demod, double[:, ::1] fmix_view):
    cdef:
        int num_mixes = 1

        Py_ssize_t demod_index_outer, demod_index_inner, mix_permutation_index

        # TODO (sjr) could probably just malloc a C array here to save a numpy call
        np.ndarray[double, ndim=1] fmix_tmp = np.ones(num_demod)
        double[::1] fmix_tmp_view = fmix_tmp

    for demod_index_outer in range(1, num_demod):
        for mix_permutation_index in range(demod_index_outer, 0, -1):
            num_mixes += 1
            fmix_tmp_view[mix_permutation_index - 1] *= -1

            for demod_index_inner in range(num_demod):
                fmix_view[num_mixes - 1][demod_index_inner] = fmix_tmp_view[demod_index_inner]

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
    unsigned long long[::1] max_phase_indices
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
    unsigned long long[::1] max_phase_indices,
    double epsilon0_c,
    bint mode_is_network
) nogil:
    cdef:
        complex_t z = demod_amp

    if not mode_is_network:
        if in_index_array(max_phase_indices, num_demod - 1):
            z = cabs(demod_amp) + 0j
        else:
            z = (
                creal(demod_amp) * cos(phases[num_demod - 1]) +
                cimag(demod_amp) * sin(phases[num_demod - 1]) +
                0j
            )

    z *= 0.5**(num_demod - 1)

    # TODO transfer

    return z * epsilon0_c * 0.5


def ad_output(
    BaseSimulation sim, Py_ssize_t node_id,
    const int[:, ::1] homs, object freq, int n, int m,
    const int[:, ::1] mask
):
    cdef:
        int ni, mi
        complex_t res = COMPLEX_0
        Py_ssize_t field_idx
        Py_ssize_t freq_idx = freq.index
        Py_ssize_t N = homs.shape[0]
        double epsilon0_c = sim.model._EPSILON0_C

    if sim.is_modal:
        if n == -1 and m == -1:
            for field_idx in range(N):
                ni = homs[field_idx][0]
                mi = homs[field_idx][1]

                if HOM.in_mask(ni, mi, mask):
                    continue

                res += sim.get_DC_out_fast(node_id, freq_idx, field_idx)

        elif n == -1 and m != -1:
            for field_idx in range(N):
                if m == homs[field_idx][1]:
                    res += sim.get_DC_out_fast(node_id, freq_idx, field_idx)

        elif n != -1 and m == -1:
            for field_idx in range(N):
                if n == homs[field_idx][0]:
                    res += sim.get_DC_out_fast(node_id, freq_idx, field_idx)

        else:
            if HOM.in_mask(n, m, mask):
                return res

            res = sim.get_DC_out_fast(node_id, freq_idx, sim.model.mode_index_map[(n, m)])

    else:
        res = sim.get_DC_out_fast(node_id, freq_idx, 0)

    if sim._audio_freq and freq.audio_order < 0:
        res = conj(res)

    return sqrt(0.5 * epsilon0_c) * res


cdef complex_t compute_amplitude(
    BaseSimulation sim,
    Py_ssize_t node_id,
    const int[:, ::1] homs,
    const int[:, ::1] mask,
    f_ref=None
):
    cdef:
        complex_t amplitude = COMPLEX_0
        complex_t modes_amp = COMPLEX_0

        Py_ssize_t field_idx
        Py_ssize_t N = homs.shape[0]
        int n, m

        list frequencies = sim._frequencies
        double f1_f, f2_f, fref
        Py_ssize_t f1_idx, f2_idx
        Py_ssize_t Nfreqs = len(frequencies)
        Py_ssize_t i, j

        complex_t inner, outer

        bint mixed = False

    if f_ref is not None:
        fref = <double>f_ref
        mixed = True

    for field_idx in range(N):
        n = homs[field_idx][0]
        m = homs[field_idx][1]

        if HOM.in_mask(n, m, mask):
            continue

        modes_amp = COMPLEX_0
        for i in range(Nfreqs):
            f1 = frequencies[i]
            f1_f = f1.f
            f1_idx = f1.index
            for j in range(Nfreqs):
                f2 = frequencies[j]
                f2_f = f2.f

                if mixed:
                    if not Math.float_eq(f1_f - f2_f, f_ref):
                        continue
                else:
                    if not Math.float_eq(f1_f, f2_f):
                        continue

                f2_idx = f2.index

                outer = sim.get_DC_out_fast(node_id, f1_idx, field_idx)
                inner = sim.get_DC_out_fast(node_id, f2_idx, field_idx)

                modes_amp += outer * conj(inner)

        amplitude += modes_amp

    return amplitude


cdef complex_t compute_amplitude_beats(
    BaseSimulation sim, Py_ssize_t node_id,
    const int[:, ::1] homs, const int[:, ::1] mask,
    double[:, :, :, ::1] beats,
    f_ref=None
):
    cdef:
        complex_t amplitude = COMPLEX_0
        complex_t modes_amp = COMPLEX_0
        complex_t inner, outer

        Py_ssize_t N = homs.shape[0]
        Py_ssize_t field_idx_outer, field_idx_inner
        int n1, m1, n2, m2
        double pd_factor

        list frequencies = sim._frequencies
        double f1_f, f2_f, fref
        Py_ssize_t f1_idx, f2_idx
        Py_ssize_t Nfreqs = len(frequencies)
        Py_ssize_t i, j

        bint mixed = False

    if f_ref is not None:
        fref = <double>f_ref
        mixed = True

    for field_idx_outer in range(N):
        n1 = homs[field_idx_outer][0]
        m1 = homs[field_idx_outer][1]

        if HOM.in_mask(n1, m1, mask):
            continue

        for field_idx_inner in range(N):
            n2 = homs[field_idx_inner][0]
            m2 = homs[field_idx_inner][1]

            pd_factor = beats[n1][m1][n2][m2]
            if pd_factor == 0.0:
                continue

            modes_amp = COMPLEX_0
            for i in range(Nfreqs):
                f1 = frequencies[i]
                f1_f = f1.f
                f1_idx = f1.index
                for j in range(Nfreqs):
                    f2 = frequencies[j]
                    f2_f = f2.f

                    if mixed:
                        if not Math.float_eq(f1_f - f2_f, fref):
                            continue
                    else:
                        if not Math.float_eq(f1_f, f2_f):
                            continue

                    f2_idx = f2.index

                    outer = sim.get_DC_out_fast(node_id, f1_idx, field_idx_outer)
                    inner = sim.get_DC_out_fast(node_id, f2_idx, field_idx_inner)

                    modes_amp += outer * conj(inner) * pd_factor

            amplitude += modes_amp

    return amplitude


cdef bint in_index_array(unsigned long long[::] indices, Py_ssize_t idx) nogil:
    cdef:
        Py_ssize_t i
        Py_ssize_t N = indices.shape[0]

    for i in range(N):
        if i == idx:
            return True

    return False
