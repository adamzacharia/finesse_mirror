#cython: boundscheck=False, wraparound=False, initializedcheck=False


cdef extern from "complex.h" nogil:
    double complex cexp(double complex z)
    double complex clog(double complex z)
    double cimag(double complex z)
    double creal(double complex z)

cdef extern from "math.h" nogil:
    double cos(double arg)
    double fabs(double arg)
    double fmax(double x, double y)
    double sin(double arg)

cdef extern from "../constants.h":
    double complex COMPLEX_0 # 0 + 0i
    double complex COMPLEX_1 # 1 + 0i


cdef inline double cnorm(double complex z) nogil:
    return creal(z) * creal(z) + cimag(z) * cimag(z)


cdef bint ceq(complex_t z1, complex_t z2) nogil:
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


cdef inline complex_t inverse_unsafe(complex_t z) nogil:
    cdef double inv_abs_sqd_z = 1.0 / cnorm(z)

    return creal(z) * inv_abs_sqd_z - 1.0j * cimag(z) * inv_abs_sqd_z


cdef complex_t cpow_re(complex_t z, double n) nogil:
    if n == 0.0:
        return COMPLEX_1

    if z == COMPLEX_0:
        return COMPLEX_0

    if n == 1.0:
        return z

    return cexp(n * clog(z))


cdef inline complex_t crotate(complex_t z, double ph) nogil:
    cdef:
        double cph = cos(ph)
        double sph = sin(ph)

    return crotate2(z, cph, sph)


cdef inline complex_t crotate2(complex_t z, double cph, double sph) nogil:
    cdef:
        double zre = creal(z)
        double zim = cimag(z)

    return zre * cph - zim * sph + 1j * (zre * sph + zim * cph)


cdef void couter(complex_t[::1] x, complex_t[::1] y, complex_t[:, ::1] out) nogil:
    cdef:
        Py_ssize_t i, j
        Py_ssize_t N = x.shape[0]
        Py_ssize_t M = y.shape[0]

    for i in range(N):
        for j in range(M):
            out[i][j] = x[i] * y[j]
