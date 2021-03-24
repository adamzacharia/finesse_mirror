from finesse.cymath.complex cimport complex_t, cnorm

cdef extern from "complex.h" nogil:
    double cabs(double complex z)
    double cimag(double complex z)
    double creal(double complex z)
    double complex conj(double complex z)

cdef extern from "math.h" nogil:
    double atan2(double y, double x)
    double fabs(double arg)
    double sqrt(double arg)

cdef extern from "constants.h":
    long double PI


cpdef inline double gouy(complex_t q) nogil:
    return atan2(creal(q), cimag(q))


cpdef inline double waist_size(complex_t q, double nr, double lambda0) nogil:
    return sqrt(lambda0 * cimag(q) / (PI * nr))


cpdef inline double divergence(complex_t q, double nr, double lambda0) nogil:
    return lambda0 / (waist_size(q, nr, lambda0) * PI)


cpdef inline double beam_size(complex_t q, double nr, double lambda0) nogil:
    return cabs(q) * sqrt(lambda0 / (nr * PI * cimag(q)))


cpdef inline double z_q(complex_t q) nogil:
    return creal(q)


cpdef inline double z_R(complex_t q) nogil:
    return cimag(q)


cpdef inline double radius_curvature(complex_t q) nogil:
    cdef:
        double z = creal(q)
        double zr = cimag(q)
        double zr_on_z = zr / z

    return z * (1 + zr_on_z * zr_on_z)


cpdef inline double defocus(complex_t q) nogil:
    cdef:
        double z = creal(q)
        double zr = cimag(q)

    return z / (z * z + zr * zr)


cpdef complex_t transform_q(
    const double[:, ::1] M,
    complex_t q1,
    double nr1,
    double nr2
) nogil

cdef complex_t c_transform_q(
    const double* M,
    complex_t q1,
    double nr,
    double nr2
) nogil

cpdef complex_t inv_transform_q(
    const double[:, ::1] M,
    complex_t q2,
    double nr1,
    double nr2
) nogil


cpdef inline double overlap(complex_t qx, complex_t qy) nogil:
    return fabs(4 * cimag(qx) * cimag(qy)) / cnorm(conj(qx) - qy)


cdef void abcd_multiply(
    const double[:, ::1] m1,
    const double[:, ::1] m2,
    double[:, ::1] out,
    bint m2_refl_transform=?
) nogil

cdef void sym_abcd_multiply(
    object[:, ::1] m1,
    object[:, ::1] m2,
    object[:, ::1] out,
    bint m2_refl_transform=?
)
