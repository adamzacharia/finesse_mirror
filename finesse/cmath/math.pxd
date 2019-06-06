cimport cython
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

# TODO: (sjr) better (correct) way to define constants?
cdef long double PI = 3.14159265358979323846
ctypedef np.complex128_t complex_t

# non-complex numeric type
ctypedef fused real_numeric_t:
    short
    int
    long
    float
    double

### Auxiliary functions

cdef inline double msign(int n):
    return -1.0 if n % 2 else 1.0

# minimum of two real numbers
cdef inline real_numeric_t nmin(real_numeric_t n, real_numeric_t m):
    return n if n < m else m

cdef double factorial(int n) # factorial of n

### Complex number functions

cdef bint ceq(complex_t z1, complex_t z2) # are complex numbers equal

cdef complex_t inv_complex(complex_t z) # compute inverse of complex number

cdef inline complex_t z_by_xphr(complex_t z, double x, double ph):
    cdef:
        complex_t zz
        double cph = cos(ph)
        double sph = sin(ph)

    zz.real = x * (z.real * cph - z.imag * sph)
    zz.imag = x * (z.real * sph + z.imag * cph)

    return zz

### Gaussian beam functions

# radius of beam at waist for beam param q, index refraction nr
cdef inline double w0_size(complex_t q, double nr):
    return sqrt(1064e-9 * q.imag / PI * nr)

# distance to waist for beam param q
cdef inline double z_q(complex_t q):
    return q.real

# Rayleigh range for beam param q
cdef inline double z_R(complex_t q):
    return q.imag
