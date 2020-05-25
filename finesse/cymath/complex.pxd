cimport numpy as np

cdef extern from "complex.h" nogil:
    double cabs(double complex z)
    double carg(double complex z)
    double complex cexp(double complex z)
    double cimag(double complex z)
    double creal(double complex z)
    double complex csqrt(double complex z)
    double complex conj(double complex z)

ctypedef np.complex128_t complex_t


cdef double cnorm(complex_t z) nogil

cdef bint ceq(complex_t z1, complex_t z2) nogil

cdef complex_t inverse_unsafe(complex_t z) nogil

cdef complex_t cpow_re(complex_t z, double n) nogil

cdef complex_t crotate(complex_t z, double ph) nogil
cdef complex_t crotate2(complex_t z, double cph, double sph) nogil

# TODO (sjr) Move to new finesse.cymath.linalg file and use
#            fused types to make it like a template function
cdef void couter(complex_t[::1] x, complex_t[::1] y, complex_t[:, ::1] out) nogil
