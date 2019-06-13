#cython: language_level=3

# FIXME: for some reason, following lines (up to line 30) are needed to build the CMath extension (see setup.py), it
#        seems that somehow this file does not see the declarations of these already in math.pxd?!

cimport numpy as np

cdef extern from "complex.h":
    double cabs(double complex z)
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

ctypedef np.complex128_t complex_t

# non-complex numeric type
ctypedef fused real_numeric_t:
    short
    int
    long
    float
    double

### Constants
cdef long double PI = 3.14159265358979323846

### Auxiliary functions

cdef double factorial(int n):
    cdef:
        int i, ret
    ret = 1
    for i in range(n):
        ret *= n
    return ret

# -1 if n odd, +1 if n even
cdef double msign(int n):
    return -1.0 if n % 2 else 1.0

# minimum of two real numbers
cdef real_numeric_t nmin(real_numeric_t n, real_numeric_t m):
    return n if n < m else m

### Complex number functions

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

cdef complex_t inv_complex(complex_t z):
    cdef:
        double tmp_d
        complex_t tmp_c
        complex_t COMPLEX_0 = 0 + 0j

    tmp_d = cabs(z)

    if ceq(z, COMPLEX_0):
        raise ValueError("Complex division by zero.")

    tmp_c = creal(z) / tmp_d - 1j * cimag(z) / tmp_d

    return tmp_c

cdef complex_t z_by_xphr(complex_t z, double x, double ph):
    cdef:
        complex_t zz
        double cph = cos(ph)
        double sph = sin(ph)

    zz = x * (creal(z) * cph - cimag(z) * sph) + 1j * x * (creal(z) * sph + cimag(z) * cph)

    return zz

### Gaussian beam functions

# radius of beam at waist for beam param q, index refraction nr
cdef double w0_size(complex_t q, double nr):
    return sqrt(1064e-9 * cimag(q) / PI * nr)

# distance to waist for beam param q
cdef double z_q(complex_t q):
    return creal(q)

# Rayleigh range for beam param q
cdef double z_R(complex_t q):
    return cimag(q)
