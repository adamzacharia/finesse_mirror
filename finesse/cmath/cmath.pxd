"""Fast C functions for common mathematical routines
used across all the various Cython extensions of Finesse."""

cimport cython
cimport numpy as np

cdef extern from "complex.h" nogil:
    double cabs(double complex z)
    double carg(double complex z)
    double complex cexp(double complex z)
    double cimag(double complex z)
    double creal(double complex z)
    double complex csqrt(double complex z)
    double complex conj(double complex z)

cdef extern from "math.h" nogil:
    double atan2(double y, double x)
    double cos(double arg)
    double exp(double arg)
    double fabs(double arg)
    double fmax(double x, double y)
    double log(double x)
    double sin(double arg)
    double sqrt(double arg)
    double asin(double arg)
    int isfinite(float arg)

cdef extern from "../constants.h":
    long double PI
    double TWO_ON_PI_QRT # (2/pi)^{1/4}
    double ROOT2
    double complex COMPLEX_0 # 0 + 0i
    double complex COMPLEX_1 # 1 + 0i

### Types

ctypedef np.complex128_t complex_t

#ctypedef fused real_numeric_t: # non-complex numeric type
#    short
#    int
#    long
#    float
#    double

cdef struct UnmPrecomputedData:
    double k
    double w0x
    double w0y
    double gouyx
    double gouyy
    double root2_on_wx
    double root2_on_wy
    complex_t inv_qx
    complex_t inv_qy
    complex_t z1x
    complex_t z1y
    complex_t z2x
    complex_t z2y


cdef class ComplexMath:
    @staticmethod
    cdef double norm(double complex z) nogil

    @staticmethod
    cdef bint eq(complex_t z1, complex_t z2) nogil

    @staticmethod
    cdef complex_t pow(complex_t z, double n) nogil

    @staticmethod
    cdef complex_t pow_cached(complex_t z, int n, complex_t* cache, int* m) nogil

    @staticmethod
    cdef int inverse(complex_t* res, complex_t z) except -1

    @staticmethod
    cdef complex_t inverse_unsafe(complex_t z) nogil

    @staticmethod
    cdef complex_t rotate(complex_t z, double ph) nogil

    @staticmethod
    cdef complex_t rotate2(complex_t z, double cph, double sph) nogil

    @staticmethod
    cdef void outer(complex_t[::1] x, complex_t[::1] y, complex_t[:, ::1] out) nogil


cdef class Gaussian:
    @staticmethod
    cdef double gouy(complex_t q) nogil

    @staticmethod
    cdef double w0_size(complex_t q, double nr, double lambda0) nogil

    @staticmethod
    cdef double w_size(complex_t q, double nr, double lambda0) nogil

    @staticmethod
    cdef double z_q(complex_t q) nogil

    @staticmethod
    cdef double z_R(complex_t q) nogil

    @staticmethod
    cdef complex_t transform_q(
        const double[:, ::1] M,
        complex_t q1,
        double nr1,
        double nr2
    ) nogil


cdef class HOM:
    @staticmethod
    cdef UnmPrecomputedData pre_compute_geometries(
        complex_t qx,
        complex_t qy,
        double nr,
        double lambda0
    ) nogil

    @staticmethod
    cdef complex_t u_nm(int n, int m, double x, double y, UnmPrecomputedData* upd) nogil

    @staticmethod
    cdef complex_t u_n(int n, double x, UnmPrecomputedData* upd) nogil

    @staticmethod
    cdef complex_t u_m(int m, double y, UnmPrecomputedData* upd) nogil

    @staticmethod
    cdef complex_t u_single_plane(
        int n, double x, double k,
        double w0, double root2_on_w,
        complex_t inv_q,
        complex_t z1, complex_t z2
    ) nogil

    @staticmethod
    cdef Py_ssize_t field_index(int n, int m, const int[:, ::1] homs) nogil

    @staticmethod
    cdef bint in_mask(int n, int m, const int[:, ::1] mask) nogil


cdef class Math:
    @staticmethod
    cdef double degrees(double x) nogil

    @staticmethod
    cdef double radians(double x) nogil

    @staticmethod
    cdef double factorial(int n) nogil

    @staticmethod
    cdef double msign(int n) nogil

    @staticmethod
    cdef int nmin(int n, int m) nogil

    @staticmethod
    cdef bint float_eq(double x, double y) nogil

    @staticmethod
    cdef double hermite(int n, double x) nogil
