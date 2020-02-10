#cython: boundscheck=False, wraparound=False, initializedcheck=False

cimport numpy as np
import numpy as np

from finesse.cmath.cmath cimport conj, creal, cimag, cexp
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


cdef extern from "../../constants.h":
    double complex COMPLEX_0


def dc_pd_output(
    BaseSimulation sim, Py_ssize_t node_id,
    const int[:, ::1] homs, const int[:, ::1] mask
):
    cdef:
        complex_t power = COMPLEX_0
        complex_t mode_power = COMPLEX_0
        complex_t inner, outer

        Py_ssize_t N = homs.shape[0]
        Py_ssize_t field_idx
        int n, m

        list frequencies = sim._frequencies
        double f1_f, f2_f
        Py_ssize_t f1_idx, f2_idx
        Py_ssize_t Nfreqs = len(frequencies)
        Py_ssize_t i, j

        double epsilon0_c = sim.model._EPSILON0_C

    for field_idx in range(N):
        n = homs[field_idx][0]
        m = homs[field_idx][1]

        if HOM.in_mask(n, m, mask):
            continue

        mode_power = COMPLEX_0
        for i in range(Nfreqs):
            f1 = frequencies[i]
            f1_f = f1.f
            f1_idx = f1.index
            for j in range(Nfreqs):
                f2 = frequencies[j]

                f2_f = f2.f
                if not Math.float_eq(f1_f, f2_f):
                    continue

                f2_idx = f2.index
                outer = sim.get_DC_out_fast(node_id, f1_idx, field_idx)
                inner = sim.get_DC_out_fast(node_id, f2_idx, field_idx)

                mode_power += outer * conj(inner)

        power += mode_power

    return creal(power) * epsilon0_c * 0.5

def mixer_pd_output(
    BaseSimulation sim, Py_ssize_t node_id,
    const int[:, ::1] homs, const int[:, ::1] mask,
    np.ndarray[double, ndim=1] freqs, double[::1] phases,
):
    cdef:
        Py_ssize_t num_demod = freqs.size
        Py_ssize_t num_mixes = 1 + num_demod * (num_demod - 1) / 2

        np.ndarray[double, ndim=2] fmix = np.ones((num_mixes, num_demod))
        double[:, ::1] fmix_view = fmix

        np.ndarray[complex_t, ndim=1] z = np.zeros(num_mixes, dtype=np.complex128)
        complex_t[::1] zview = z

        Py_ssize_t mix_index
        double f_ref

        complex_t dm_amp

        double power
        double epsilon0_c = sim.model._EPSILON0_C

    _create_mix_table(num_demod, fmix_view)

    for mix_index in range(num_mixes):
        f_ref = np.sum(fmix[mix_index] * freqs)
        zview[mix_index] = _get_mixed_amplitude(
            sim, node_id,
            mix_index,
            homs, mask,
            f_ref
        )

    dm_amp = _set_demodulation_phase(num_demod, zview, fmix_view, num_mixes, phases)
    power = _get_demodulation_signal(num_demod, dm_amp, phases, epsilon0_c)

    return power


cdef _create_mix_table(Py_ssize_t num_demod, double[:, ::1] fmix_view):
    cdef:
        int num_mixes = 1

        Py_ssize_t demod_index_outer, mix_permutation_index

        np.ndarray[double, ndim=1] fmix_tmp = np.ones(num_demod)
        double[::1] fmix_tmp_view = fmix_tmp

    for demod_index_outer in range(1, num_demod):
        for mix_permutation_index in range(demod_index_outer, 0, -1):
            num_mixes += 1
            fmix_tmp_view[mix_permutation_index - 1] *= -1
            fmix_view[num_mixes - 1][:] = fmix_tmp_view[:]


cdef complex_t _get_mixed_amplitude(
    BaseSimulation sim,
    Py_ssize_t node_id,
    Py_ssize_t mix_index,
    const int[:, ::1] homs,
    const int[:, ::1] mask,
    double f_ref
):
    cdef:
        complex_t amplitude = COMPLEX_0
        complex_t modes_amp = COMPLEX_0

        Py_ssize_t field_idx
        Py_ssize_t N = homs.shape[0]
        int n, m

        list frequencies = sim._frequencies
        double f1_f, f2_f
        Py_ssize_t f1_idx, f2_idx
        Py_ssize_t Nfreqs = len(frequencies)
        Py_ssize_t i, j

        complex_t inner, outer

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

                if Math.float_eq(f1_f - f2_f, f_ref):
                    continue

                f2_idx = f2.index

                outer = sim.get_DC_out_fast(node_id, f1_idx, field_idx)
                inner = sim.get_DC_out_fast(node_id, f2_idx, field_idx)

                modes_amp += outer * conj(inner)

        amplitude += modes_amp

    return amplitude


cdef complex_t _set_demodulation_phase(
    Py_ssize_t num_demod,
    complex_t[::1] zview,
    double[:, ::1] fmix_view,
    Py_ssize_t num_mixes,
    double[::1] phases
) nogil:
    cdef:
        Py_ssize_t demod_index, mix_index
        complex_t demod_amp = COMPLEX_0

        double* phi = <double*> malloc(num_mixes * sizeof(double))

    for demod_index in range(num_demod - 1):
        # TODO max phase (need way round phases[demod_index] == "max"
        #      as don't want to store anything other than doubles in
        #      phases in order to use memory-views)
        for mix_index in range(num_mixes):
            phi[mix_index] -= (
                phases[demod_index] * fmix_view[mix_index][demod_index]
            )

    for mix_index in range(num_mixes):
        demod_amp += zview[mix_index] * cexp(1j * phi[mix_index])

    free(phi)

    return demod_amp


cdef double _get_demodulation_signal(
    Py_ssize_t num_demod,
    complex_t demod_amp,
    double[::1] phases,
    double epsilon0_c
) nogil:
    cdef:
        double P

    # TODO mode == network
    # TODO max phase (see note in _set_demodulation_phase above)

    P = (
        creal(demod_amp) * cos(phases[num_demod - 1]) +
        cimag(demod_amp) * sin(phases[num_demod - 1])
    )

    P *= 0.5**(num_demod - 1)

    # TODO transfer

    return P * epsilon0_c * 0.5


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
