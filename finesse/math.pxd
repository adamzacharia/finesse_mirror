# TODO: (sjr) might need long double overloads here instead of just double
cdef extern from "math.h":
    double cabs(double complex z)
    double fabs(double arg)
    double fmax(double x, double y)
    double sqrt(double arg)

# TODO: (sjr) better (correct) way to define constants?
cdef long double PI = 3.14159265358979323846
ctypedef np.complex128_t complex_t

### Auxiliary functions

cdef inline double msign(int n):
    return -1.0 if n % 2 else 1.0


### Complex number functions

cdef bool ceq(complex_t z1, complex_t z2) # are complex numbers equal

cdef complex_t inv_complex(complex_t z) # compute inverse of complex number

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
