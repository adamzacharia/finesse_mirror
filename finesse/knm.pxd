cimport numpy as np
from finesse.cmath cimport complex_t # type: np.complex128_t (i.e. double complex)

cdef class KnmMatrix:
    cdef:
        readonly np.ndarray data
        complex_t[:, ::1] data_view
        complex_t* ptr
        int stride1
        int stride2
        readonly np.ndarray modes
        int[:, ::1] modes_view

        object model
        object comp
        unicode kdir

cdef extern from "constants.h":
    double complex COMPLEX_0 # 0 + 0i
    double complex COMPLEX_1 # 1 + 0i
    double complex COMPLEX_I # 0 + 1i

cdef complex_t rev_gouy(
    complex_t k,
    int n1, int m1, int n2, int m2,
    complex_t qx1, complex_t qy1,
    complex_t qx2, complex_t qy2
) nogil

cdef complex_t S_g(complex_t X, complex_t XS, complex_t F, complex_t FS, int m1, int m2) nogil
cdef complex_t S_u(complex_t X, complex_t XS, complex_t F, complex_t FS, int m1, int m2) nogil

cdef complex_t k_mm(
    int m1, int m2,
    complex_t q1, complex_t q2,
    double gamma,
    double nr, double lambda0
) nogil

cdef void _bayer_helms_outer_loop(
    complex_t[:, ::1] out,
    complex_t qx1, complex_t qy1,
    complex_t qx2, complex_t qy2,
    double xgamma, double ygamma,
    double nr_out,
    const int[:, ::1] homs,
    double lambda0,
    bint reverse_gouy,
    Py_ssize_t outer_index,
    Py_ssize_t N
) nogil
