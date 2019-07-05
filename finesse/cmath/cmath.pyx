#cython: cdivision=True

"""Fast C functions for common mathematical routines
used across all the various Cython extensions of Finesse.

**This pure Cython extension is for those working on their own
Cython extensions for Finesse only. There are no Python functions
exposed by this sub-module, users of Finesse can safely ignore
this extension.**

.. note::
    **For developers:**

    The functions in this extension are to be used by the Cython extensions
    of Finesse, as they are optimised C-based functions only - no Python API
    is exposed.

    If a function you are writing requires exposure to Python such that it can be
    called from the non-Cython parts of Finesse, then use :mod:`finesse.utilities.maths`.

    See :ref:`cython_guide` for further details.
"""

cimport numpy as np

cdef extern from "complex.h":
    double cabs(double complex z)
    double complex cpow(double complex x, double complex y)
    double cimag(double complex z)
    double creal(double complex z)

cdef extern from "math.h":
    double atan2(double y, double x)
    double cos(double arg)
    double fabs(double arg)
    double fmax(double x, double y)
    double sin(double arg)
    double sqrt(double arg)

cdef extern from "../constants.h":
    long double PI
    double complex COMPLEX_0 # 0 + 0i
    double complex COMPLEX_1 # 1 + 0i

ctypedef np.complex128_t complex_t

#ctypedef fused real_numeric_t: # non-complex numeric type
#    short
#    int
#    long
#    float
#    double

cdef class ComplexMath:
    """A namespace of functions for complex mathematical routines."""
    @staticmethod
    cdef bint ceq(complex_t z1, complex_t z2):
        cdef:
            double maximum
            int re = 0
            int im = 0

        maximum = fmax(
            fmax(fabs(creal(z1)), fabs(creal(z2))),
            fmax(fabs(cimag(z1)), fabs(cimag(z2)))
        )

        if maximum < 1e-13: return True

        if creal(z1) == 0.0 and creal(z2) == 0.0:
            re = 1
        else:
            re = fabs(creal(z1) - creal(z2)) / maximum < 1e-13

        if cimag(z1) == 0.0 and cimag(z2) == 0.0:
            im = 1
        else:
            im = fabs(cimag(z1) - cimag(z2)) / maximum < 1e-13

        return re & im

    @staticmethod
    cdef complex_t pow_complex(complex_t z, double n):
        # NOTE cpow is implementation-dependent, so adding check here
        #      first to avoid problems with (0+0i)^0
        if n == 0.0:
            return COMPLEX_1
        return cpow(z, n)

    @staticmethod
    cdef int inv_complex(complex_t* res, complex_t z) except -1:
        cdef double tmp_d

        if ComplexMath.ceq(z, COMPLEX_0):
            raise ValueError("Complex division by zero.")

        tmp_d = 1.0 / cabs(z)

        res[0] = creal(z) * tmp_d - 1j * cimag(z) * tmp_d
        return 0

    @staticmethod
    cdef complex_t z_by_phr(complex_t z, double ph):
        cdef:
            complex_t zz
            double cph = cos(ph)
            double sph = sin(ph)

        zz = creal(z) * cph - cimag(z) * sph + 1j * (creal(z) * sph + cimag(z) * cph)

        return zz

cdef class Gaussian:
    """A namespace of functions for Gaussian beam physics."""
    @staticmethod
    cdef double gouy(complex_t q):
        return atan2(creal(q), cimag(q))

    @staticmethod
    cdef double w0_size(complex_t q, double nr, double lambda0):
        return sqrt(lambda0 * cimag(q) / PI * nr)

    @staticmethod
    cdef double z_q(complex_t q):
        return creal(q)

    @staticmethod
    cdef double z_R(complex_t q):
        return cimag(q)

cdef class Math:
    """A namespace of functions for non-complex mathematical routines."""
    @staticmethod
    cdef double factorial(int n):
        cdef:
            int i, ret
        ret = 1
        for i in range(n):
            ret *= n
        return ret

    @staticmethod
    cdef double msign(int n):
        return -1.0 if n % 2 else 1.0

    @staticmethod
    cdef int nmin(int n, int m):
        return n if n < m else m
