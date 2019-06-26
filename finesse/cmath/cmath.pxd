"""Fast C functions for common mathematical routines
used across all the various Cython extensions of Finesse."""

cimport cython
cimport numpy as np

cdef extern from "complex.h":
    double cabs(double complex z)
    double carg(double complex z)
    double cimag(double complex z)
    double creal(double complex z)
    double csqrt(double complex z)

cdef extern from "math.h":
    double cos(double arg)
    double exp(double arg)
    double fabs(double arg)
    double fmax(double x, double y)
    double sin(double arg)
    double sqrt(double arg)

### Types

ctypedef np.complex128_t complex_t

# non-complex numeric type
#ctypedef fused real_numeric_t:
#    short
#    int
#    long
#    float
#    double

cdef class ComplexMath:
    @staticmethod
    cdef bint ceq(complex_t z1, complex_t z2)

    @staticmethod
    cdef complex_t pow_complex(complex_t z, double n)

    @staticmethod
    cdef complex_t inv_complex(complex_t z)

    @staticmethod
    cdef complex_t z_by_phr(complex_t z, double ph)

    @staticmethod
    cdef complex_t z_by_xphr(complex_t z, double x, double ph)

cdef class Gaussian:
    @staticmethod
    cdef double w0_size(complex_t q, double nr)

    @staticmethod
    cdef double z_q(complex_t q)

    @staticmethod
    cdef double z_R(complex_t q)

cdef class Math:
    @staticmethod
    cdef double factorial(int n)

    @staticmethod
    cdef double msign(int n)

    @staticmethod
    cdef int nmin(int n, int m)
