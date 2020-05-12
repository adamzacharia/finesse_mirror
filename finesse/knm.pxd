cimport numpy as np
from finesse.cmath cimport complex_t # type: np.complex128_t (i.e. double complex)

cdef extern from "constants.h":
    double complex COMPLEX_0 # 0 + 0i
    double complex COMPLEX_1 # 1 + 0i
    double complex COMPLEX_I # 0 + 1i


cdef class KnmMatrix:
    cdef:
        readonly np.ndarray data
        complex_t[:, ::1] data_view
        complex_t* ptr
        int stride1
        int stride2
        readonly np.ndarray modes
        int[:, ::1] modes_view

        object comp
        unicode kdir


cdef class KnmWorkspace:
    cdef:
        readonly complex_t q1
        readonly complex_t q2
        readonly bint matched
        readonly complex_t gamma
        readonly bint aligned
        readonly double nr
        readonly double lambda0

        double gouy1
        double gouy2

        complex_t K_conj
        complex_t k1
        double K0

        complex_t X
        complex_t XS
        complex_t F
        complex_t FS

        complex_t ex

    cdef void recompute_cache(self, complex_t q1, complex_t q2, double gamma) nogil
    cdef void compute_mismatch_params(self, complex_t q1, complex_t q2) nogil
    cdef void compute_misalignment_params(self, double gamma) nogil


cdef complex_t rev_gouy(
    complex_t k,
    int n1, int m1, int n2, int m2,
    KnmWorkspace kws_x, KnmWorkspace kws_y,
) nogil

cdef complex_t S_g(complex_t X, complex_t XS, complex_t F, complex_t FS, int m1, int m2) nogil
cdef complex_t S_u(complex_t X, complex_t XS, complex_t F, complex_t FS, int m1, int m2) nogil

cdef complex_t k_mm(
    int m1, int m2,
    KnmWorkspace kws,
) nogil

cdef complex_t k_nmnm(
    int n1, int m1,
    int n2, int m2,
    KnmWorkspace kws_x, KnmWorkspace kws_y,
) nogil

cdef void _bayer_helms_outer_loop(
    complex_t[:, ::1] out,
    const int[:, ::1] homs,
    KnmWorkspace kws_x, KnmWorkspace kws_y,
    Py_ssize_t outer_index,
    Py_ssize_t N
) nogil
