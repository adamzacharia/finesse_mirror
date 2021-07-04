from finesse.cymath.complex cimport complex_t

cdef class Map:
    cdef:
        double[::1] x
        double[::1] y
        double[:, ::1] phase_map

    cdef readonly:
        complex_t[:, ::1] z
