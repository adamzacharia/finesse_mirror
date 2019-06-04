import cython
import numpy as np
cimport numpy as np

from math cimport complex_t # type: np.complex128_t
# complex functions
from math cimport ceq, inv_complex
# gaussian beam functions
from math cimport w0_size, z_R, z_q
# other (auxiliary) functions
from math cimport msign

# TODO: (sjr) define COMPLEX_0, COMPLEX_1 etc. in math.pxd and cimport here?

cdef complex_t k_mm(
    int m1, int m2,
    complex_t q1, complex_t q2,
    double gamma,
    double nr
):
    cdef:
        complex_t COMPLEX_0 = 0 + 0j
        complex_t COMPLEX_1 = 1 + 0j
        complex_t COMPLEX_i = 0 + 1j
        double Theta, K0
        double gg0, z2z0
        double zr
        double out1
        complex_t K
        complex_t XS, X, FS, F
        complex_t ex
        complex_t k1, x1, x2
        complex_t out2, out3

    # TODO: (sjr) confusing set of computations, I need to document this properly (using Living
    #       review Section 9.16 and/or Bayer-Helms coupling coeff. paper)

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

    Theta = w0_size(q2, nr) / z_R(q2)

    if gamma == 0.0:
        x1 = x2 = XS = X = ex = COMPLEX_0
        gg0 = 0.0
    else:
        # gamma/gamma^hat_0
        gg0 = gamma / Theta

        # z^hat_2 / z^hat_0
        z2z0 = z_q(q2) / z_R(q2)

        # inner bracket of X^hat
        x1 = complex_t(z2z0, 0.0) - COMPLEX_i
        # inner bracket of X
        x2 = complex_t(z2z0, 0.0) + (COMPLEX_1 + 2.0 * K.conjugate())*COMPLEX_i

        # multiply by k1 which is (1 + K*)^(-0.5)
        # also multiply inner brackets calculated above by gamma/gamma^hat_0 factor
        XS = gg0 * x1 * k1 # X^hat
        X = gg0 * x2 * k1 # X
        ex = 0.5 * XS * X

    out1 = msign(m2)
    # TODO: (sjr) implement rest of function (see kat_aa.c lines 725 onwards)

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

@cython.boundscheck(False) # disable bounds checking
@cython.wraparound(False) # disable negative indexing
cdef np.ndarray[complex_t, ndim=2] run_bayer_helms(
    complex_t qx1, complex_t qy1,
    complex_t qx2, complex_t qy2,
    double xgamma, double ygamma,
    double nr_out,
    int nhoms
):
    cdef:
        np.ndarray[complex_t, ndim=2] knm = np.zeros((nhoms, nhoms), dtype=np.complex128_t)
        Py_ssize_t n = 0
        Py_ssize_t m = 0
        int n1, n2, m1, m2

    # declare knm_view as a contiguous memory view on knm
    cdef complex_t[:, ::1] knm_view = knm

    while n < nhoms:
        while m < nhoms:
            # TODO: (sjr) need to get tem modes from field indices like in C code:
            # n1, m1 = get_tem_modes_from_field_index(n)
            # n2, m2 = get_tem_modes_from_field_index(m)
            knm_view[n][m] = k_nmnm(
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

# TODO: (sjr) should I use SuiteSparse_long in arguments here (for xgamma etc.) as in cmatrix.pyx? might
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
    cdef double BETA_SCALE = 2.0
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
