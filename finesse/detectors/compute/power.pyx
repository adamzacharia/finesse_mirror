#cython: boundscheck=False, wraparound=False, initializedcheck=False

from finesse.cmath.cmath cimport conj, creal
from finesse.cmath.cmath cimport sqrt
from finesse.cmath cimport complex_t
from finesse.cmath cimport Math
from finesse.cmath cimport ComplexMath
from finesse.cmath cimport Gaussian
from finesse.cmath cimport HOM

from finesse.simulations cimport BaseSimulation

cdef extern from "../../constants.h":
    double complex COMPLEX_0

# TODO mixer type power detector computations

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
