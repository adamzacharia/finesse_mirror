#cython: boundscheck=False, wraparound=False, initializedcheck=False

from finesse.cmath.cmath cimport conj
from finesse.cmath.cmath cimport sqrt
from finesse.cmath cimport complex_t
from finesse.cmath cimport Math
from finesse.cmath cimport ComplexMath
from finesse.cmath cimport Gaussian

from finesse.simulations cimport BaseSimulation

cdef extern from "../../constants.h":
    double complex COMPLEX_0

# TODO power detector computations

def ad_output(BaseSimulation sim, Py_ssize_t node_id, int[:, ::1] homs, object freq, int n, int m):
    cdef:
        complex_t res = COMPLEX_0
        Py_ssize_t field_idx
        Py_ssize_t freq_idx = freq.index
        Py_ssize_t N = homs.shape[0]
        double epsilon0_c = sim.model._EPSILON0_C

    if sim.is_modal:
        if n == -1 and m == -1:
            for field_idx in range(N):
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
            res = sim.get_DC_out_fast(node_id, freq_idx, sim.model.mode_index_map[(n, m)])

    else:
        res = sim.get_DC_out_fast(node_id, freq_idx, 0)

    if sim._audio_freq and freq.audio_order < 0:
        res = conj(res)

    return sqrt(0.5 * epsilon0_c) * res
