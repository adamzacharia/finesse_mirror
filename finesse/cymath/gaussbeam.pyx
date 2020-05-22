#cython: boundscheck=False, wraparound=False, initializedcheck=False

cdef extern from "complex.h" nogil:
    double cabs(double complex z)
    double cimag(double complex z)
    double creal(double complex z)

cdef extern from "math.h" nogil:
    double atan2(double y, double x)
    double sqrt(double arg)

cdef extern from "../constants.h":
    long double PI


cdef inline double gouy(complex_t q) nogil:
    return atan2(creal(q), cimag(q))


cdef inline double waist_size(complex_t q, double nr, double lambda0) nogil:
    return sqrt(lambda0 * cimag(q) / (PI * nr))


cdef inline double beam_size(complex_t q, double nr, double lambda0) nogil:
    return cabs(q) * sqrt(lambda0 / (nr * PI * cimag(q)))


cdef inline double z_q(complex_t q) nogil:
    return creal(q)


cdef inline double z_R(complex_t q) nogil:
    return cimag(q)


cdef complex_t transform_q(
    const double[:, ::1] M,
    complex_t q1,
    double nr1,
    double nr2
) nogil:
    cdef:
        complex_t q1_factor = q1 / nr1

    return nr2 * (M[0][0] * q1_factor + M[0][1]) / (M[1][0] * q1_factor + M[1][1])
