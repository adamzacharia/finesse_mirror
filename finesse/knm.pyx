import cython
import numpy as np
cimport numpy as np

from libc.math cimport max

ctypedef np.complex128_t complex_t

# TODO: ceq, inv_complex and other functions of this ilk should probably
#       go in a separate mathematical utilities cython file (look into .pxd files)

cdef ceq(complex_t z1, complex_t z2):
    cdef:
        double maximum
        int re = 0
        int im = 0

    maximum = max(
        max(abs(z1.real), abs(z2.real)),
        max(abs(z1.imag), abs(z2.imag))
    )

    if maximum < 1e-13: return True

    if z1.real == 0.0 and z2.real == 0.0:
        re = 1
    else:
        re = abs(z1.real - z2.real) / maximum < 1e-13

    if z1.imag == 0.0 and z2.imag == 0.0:
        im = 1
    else:
        im = abs(z1.imag - z2.imag) / maximum < 1e-13

    return re & im

cdef inv_complex(complex_t z):
    cdef:
        double tmp_d
        complex_t tmp_c

    tmp_d = abs(z)

    # TODO: check if z == COMPLEX_0 and give error if so

    tmp_c.real = z.real / tmp_d
    tmp_c.imag = -z.imag / tmp_d

    return tmp_c

cdef complex_t k_mm(
    int m1, int m2,
    complex_t q1, complex_t q2,
    double gamma,
    double nr
):
    cdef:
        complex_t COMPLEX_0 = 0 + 0j
        complex_t COMPLEX_1 = 1 + 0j
        double Theta, K0
        double gg0, z2z0
        double zr
        double out1
        complex_t K
        complex_t XS, X, FS, F
        complex_t ex
        complex_t k1, x1, x2
        complex_t out2, out3

    if ceq(q1, q2):
        K = COMPLEX_0
        K0 = 0.0
        k1 = COMPLEX_1
        FS = COMPLEX_0
        F = COMPLEX_0
    else:
        zr = 1.0 / q2.imag
        K.real = 0.5 * (q1.imag - q2.imag) * zr
        K.imag = 0.5 * (q1.real - q2.real) * zr
        K0 = 2 * K.real
        k1 = inv_complex(np.sqrt(COMPLEX_1 + K.conjugate()))
        FS = 0.5 * K / (1.0 + K0)
        F = 0.5 * K.conjugate()

    # TODO: implement rest of function (see kat_aa.c lines 696 onwards)

cdef complex_t k_nmnm(
    int n1, int m1,
    int n2, int m2,
    complex_t qx1, complex_t qy1,
    complex_t qy1, complex_t qy2,
    double xgamma, double ygamma,
    double nr
):
    cdef:
        complex_t COMPLEX_0 = 0 + 0j
        complex_t COMPLEX_1 = 1 + 0j
        complex_t z1, z2

    if xgamma == 0 and ygamma == 0:
        if ceq(qx1, qx2) and ceq(qy1, qy2):
            if n1 == n2 and m1 == m2:
                return COMPLEX_1
            else:
                return COMPLEX_0

    z1 = k_mm(n1, n2, qx1, qx2, xgamma, nr)
    z2 = k_mm(m1, m2, qy1, qy2, -ygamma, nr)

    return z1 * z2


cdef np.ndarray[complex_t, ndim=2] run_bayer_helms(
    complex_t qx1, complex_t qy1,
    complex_t qx2, complex_t qy2,
    double xgamma, double ygamma,
    double nr_out,
    int nhoms
):
    cdef:
        np.ndarray[complex_t, ndim=2] knm = np.zeros((nhoms, nhoms), dtype=np.complex128_t)
        int n = 0
        int m = 0
        int n1, n2, m1, m2

    while n < nhoms:
        while m < nhoms:
            # TODO: need to get tem modes from field indices like in C code:
            # n1, m1 = get_tem_modes_from_field_index(n)
            # n2, m2 = get_tem_modes_from_field_index(m)
            knm[n][m] = k_nmnm(
                n1, m1,
                n2, m2,
                qx1, qy1,
                qx2, qy2,
                xgamma, ygamma,
                nr_out
            )
            m += 1
        n += 1

    return knm

# TODO: should I use SuiteSparse_long in arguments here (for xgamma etc.) as in cmatrix.pyx? might
#       cause problems just using double
cpdef np.ndarray[complex_t, ndim=2] make_knm_matrix(
    complex_t qx1, complex_t qy1,
    complex_t qx2, complex_t qy2,
    double xgamma, double ygamma,
    double nr1, double nr2,
    int knm_dir,
    int nhoms
):
    # scaling for misalignment angles
    BETA_SCALE = 2.0
    if knm_dir == 1: # n1 -> n1 (reflection at port n1)
        return run_bayer_helms(
            qx1, qy1, qx2, qy2, BETA_SCALE * xgamma, BETA_SCALE * ygamma, nr1, nhoms
        )
    elif knm_dir == 2: # n1 -> n2 (transmission from port n1 -> n2)
        gamma_factor = -(1 - nr1/nr2)
        return run_bayer_helms(
            qx1, qy1, qx2, qy2, gamma_factor * xgamma, gamma_factor * ygamma, nr2, nhoms
        )
    elif knm_dir == 3: # n2 -> n1 (transmission from port n2 -> n1)
        gamma_factor = (1 - nr2/nr1)
        return run_bayer_helms(
            qx1, qy1, qx2, qy2, -gamma_factor * xgamma, gamma_factor * ygamma, nr1, nhoms
        )
    else: # n2 -> n2 (reflection at port n2)
        return run_bayer_helms(
            qx1, qy1, qx2, qy2, BETA_SCALE * xgamma, -BETA_SCALE * ygamma, nr2, nhoms
        )
