cdef struct constants:
    long double pi
    double clight
    double lambda0
    double epsilon
    double epsilon0_c
    double unit_vacuum

cdef class Constants:
    cdef constants consts
