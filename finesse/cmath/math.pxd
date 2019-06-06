#cython: language_level=3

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

### Types

ctypedef np.complex128_t complex_t

# non-complex numeric type
ctypedef fused real_numeric_t:
    short
    int
    long
    float
    double

### Constants

cdef long double PI

### Auxiliary functions

cdef double factorial(int n) # factorial of n

cdef double msign(int n) # -1 if n odd, +1 if m even

cdef real_numeric_t nmin(real_numeric_t n, real_numeric_t m) # minimum of two real numbers

### Complex number functions

cdef bint ceq(complex_t z1, complex_t z2) # are complex numbers equal

cdef complex_t inv_complex(complex_t z) # compute inverse of complex number

cdef complex_t z_by_xphr(complex_t z, double x, double ph) # rotation by phase and real scaling

### Gaussian beam functions

cdef double w0_size(complex_t q, double nr) # radius of beam at waist for beam param q, index refraction nr

cdef double z_q(complex_t q) # distance to waist for beam param q

cdef double z_R(complex_t q) # Rayleigh range for beam param q
