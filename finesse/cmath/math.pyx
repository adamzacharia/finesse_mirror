# FIXME: for some reason, following lines are needed to build the CMath extension (see setup.py), it
#        seems that somehow this file does not see the declarations of these already in math.pxd?!

#cimport numpy as np
#cdef extern from "complex.h":
#    double cabs(double complex z)
#
#cdef extern from "math.h":
#    double fabs(double arg)
#    double fmax(double x, double y)
#
#ctypedef np.complex128_t complex_t

cdef double factorial(int n):
    cdef:
        int i, ret
    ret = 1
    for i in range(n):
        ret *= n
    return ret

cdef bint ceq(complex_t z1, complex_t z2):
    cdef:
        double maximum
        int re = 0
        int im = 0

    maximum = fmax(
        fmax(fabs(z1.real), fabs(z2.real)),
        fmax(fabs(z1.imag), fabs(z2.imag))
    )

    if maximum < 1e-13: return True

    if z1.real == 0.0 and z2.real == 0.0:
        re = 1
    else:
        re = fabs(z1.real - z2.real) / maximum < 1e-13

    if z1.imag == 0.0 and z2.imag == 0.0:
        im = 1
    else:
        im = fabs(z1.imag - z2.imag) / maximum < 1e-13

    return re & im

cdef complex_t inv_complex(complex_t z):
    cdef:
        double tmp_d
        complex_t tmp_c

    tmp_d = cabs(z)

    # TODO: (sjr) check if z == COMPLEX_0 and give error if so

    tmp_c.real = z.real / tmp_d
    tmp_c.imag = -z.imag / tmp_d

    return tmp_c
