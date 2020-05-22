from finesse.cymath.complex cimport complex_t

cdef double gouy(complex_t q) nogil

cdef double waist_size(complex_t q, double nr, double lambda0) nogil
cdef double beam_size(complex_t q, double nr, double lambda0) nogil

cdef double z_q(complex_t q) nogil
cdef double z_R(complex_t q) nogil

cdef complex_t transform_q(
    const double[:, ::1] M,
    complex_t q1,
    double nr,
    double lambda0
) nogil
