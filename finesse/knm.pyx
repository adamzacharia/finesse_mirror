#cython: language_level=3

import cython
import numpy as np
cimport numpy as np

# TODO: (sjr) it might be worth using double complex throughout the various
# functions in math.pxd/.pyx and in this file whilst only switching to np.complex128_t
# for the dtype of the returned knm matrix -- there shouldn't be a problem with this
# as long as we're careful, see:
# https://stackoverflow.com/questions/30054019/complex-numbers-in-cython
#
# --> the reason for switching is that using this np.complex128_t everywhere results
#     in Python interaction which can be avoided

# FIXME: something is going wrong with imports / the CMath extension here as we get loads of errors
#        when trying to compile the Cython file via setup.py (when using cimports here) stating
#        "'CMath.pxd' not found, 'CMath/ceq.pxd' not found, ... etc."
#        -> the extension builds successfully when using normal imports rather than cimports here
#           but that is definitely NOT what we want to do here as normal imports introduces lots
#           of Python interaction. ALL functions in the CMath extension should only ever be cimported
#           as they are just C functions really.

ctypedef np.complex128_t complex_t

#from CMath cimport complex_t # type: np.complex128_t
# complex functions
from .CMath import ceq, inv_complex, z_by_xphr
# gaussian beam functions
from .CMath import w0_size, z_R, z_q
# other (auxiliary) functions
from .CMath import factorial, msign, nmin
# cmath functions (in "math.h")
from .CMath import exp, sqrt
# complex math functions (in "complex.h")
from .CMath import creal, cimag, csqrt

# TODO: (sjr) define COMPLEX_0, COMPLEX_1 etc. in math.pxd and cimport here?

@cython.cdivision(True)
cdef complex_t S_g(complex_t X, complex_t XS, complex_t F, complex_t FS, int m1, int m2):
    cdef:
        complex_t COMPLEX_0 = 0 + 0j
        int s1, s2
        complex_t z, z1, z2
        complex_t nom1, nom2
        double denom1, denom2
        int i, j, k # loop indices

    if m1 == 0 or m1 == 1:
        s1 = 0
    else:
        if m1 % 2: # m1 odd
            s1 = int((m1 - 1) / 2)
        else: # m1 even
            s1 = int(m1 / 2)

    if m2 == 0 or m2 == 1:
        s2 = 0
    else:
        if m2 % 2: # m2 odd
            s2 = int((m2 - 1) / 2)
        else: # m2 even
            s2 = int(m2 / 2)

    z = COMPLEX_0
    # optimised for-loop
    # see: https://stackoverflow.com/questions/21382180/cython-pure-c-loop-optimization
    for i in range(1 + s1):
        for j in range(1 + s2):
            nom1 = XS**(m1 - 2 * i) * X**(m2 - 2 * j)
            denom1 = factorial(m1 - 2 * i) * factorial(m2 - 2 * j)
            z1 = nom1 * msign(i) / denom1
            z2 = COMPLEX_0
            for k in range(1 + nmin(i , j)):
                nom2 = FS**(i - k) * F**(j - k)
                denom2 = factorial(2 * k) * factorial(i - k) * factorial(j - k)
                z2 += nom2 * msign(k) / denom2
            z += z1 * z2

    return z

@cython.cdivision(True)
cdef complex_t S_u(complex_t X, complex_t XS, complex_t F, complex_t FS, int m1, int m2):
    cdef:
        complex_t COMPLEX_0 = 0 + 0j
        int s3, s4
        complex_t z, z1, z2
        complex_t nom1, nom2
        double denom1, denom2
        int i, j, k # loop indices

    if m1 == 0 or m2 == 0:
        return COMPLEX_0

    if m1 == 1 or m1 == 2:
        s3 = 0
    else:
        if m1 % 2: # m1 odd -> (m1 - 1) even
            s3 = int((m1 - 1) / 2)
        else: # m1 even -> (m1 - 1) odd
            s3 = int((m1 - 2) / 2)

    if m2 == 1 or m2 == 2:
        s4 = 0
    else:
        if m2 % 2: # m2 off -> (m2 -1) even
            s4 = int((m2 - 1) / 2)
        else:
            s4 = int((m2 - 2) / 2)

    z = COMPLEX_0
    for i in range(1 + s3):
        for j in range(1 + s4):
            nom1 = XS**(m1 - 2 * i - 1) * X**(m2 - 2 * j - 1)
            denom1 = factorial(m1 - 2 * i - 1) * factorial(m2 - 2 * j - 1)
            z1 = nom1 * msign(i) / denom1
            z2 = COMPLEX_0
            for k in range(1 + nmin(i, j)):
                nom2 = FS**(i - k) * F**(j - k)
                denom2 = factorial(2 * k + 1) * factorial(i - k) * factorial(j - k)
                z2 += nom2 * msign(k) / denom2
            z += z1 * z2

    return z

@cython.cdivision(True)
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
        complex_t out2
        complex_t sg, su

    # TODO: (sjr) confusing set of computations, I need to document this properly (using Living
    #       review Section 9.16 and/or Bayer-Helms coupling coeff. paper)

    if ceq(q1, q2):
        K = COMPLEX_0
        K0 = 0.0
        k1 = COMPLEX_1
        FS = COMPLEX_0
        F = COMPLEX_0
    else:
        #zr = 1.0 / q2.imag
        zr = 1.0 / cimag(q2)
        #K.real = 0.5 * (q1.imag - q2.imag) * zr
        #K.imag = 0.5 * (q1.real - q2.real) * zr
        K = 0.5 * (cimag(q1) - cimag(q2)) * zr + 0.5 * (creal(q1) - creal(q2)) * zr * 1.0j
        #K0 = 2 * K.real
        K0 = 2.0 * creal(K)
        k1 = inv_complex(csqrt(COMPLEX_1 + K.conjugate()))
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
        x1 = z2z0 + 0.0j - COMPLEX_i
        # inner bracket of X
        x2 = z2z0 + 0.0j + (COMPLEX_1 + 2.0 * K.conjugate())*COMPLEX_i

        # multiply by k1 which is (1 + K*)^(-0.5)
        # also multiply inner brackets calculated above by gamma/gamma^hat_0 factor
        XS = gg0 * x1 * k1 # X^hat
        X = gg0 * x2 * k1 # X
        ex = 0.5 * XS * X

    out1 = msign(m2)
    out2 = (
        (COMPLEX_1 + K.conjugate())**(0.5*(-m1 - m2 - 1)) *
        sqrt(factorial(m1) * factorial(m2) * (1 + K0)**(m1 + 0.5))
    )

    sg = S_g(X, XS, F, FS, m1, m2)
    su = S_u(X, XS, F, FS, m1, m2)

    #return z_by_xphr(out2 * (sg - su), out1 * exp(-ex.real), ex.imag)
    return z_by_xphr(out2 * (sg - su), out1 * exp(-creal(ex)), cimag(ex))

cdef complex_t k_nmnm(
    int n1, int m1,
    int n2, int m2,
    complex_t qx1, complex_t qy1,
    complex_t qx2, complex_t qy2,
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
    int[:, ::1] all_tem_HG
):
    cdef:
        Py_ssize_t N = all_tem_HG.shape[0]
        #np.ndarray[complex_t, ndim=2] knm = np.zeros((nhoms, nhoms), dtype=np.complex128)
        np.ndarray[complex_t, ndim=2] knm = np.zeros((N, N), dtype=np.complex128)
        #Py_ssize_t n = 0
        #Py_ssize_t m = 0
        int n1, n2, m1, m2
        Py_ssize_t i, j

    # declare knm_view as a contiguous memory view on knm
    cdef complex_t[:, ::1] knm_view = knm

    for i in range(N):
        n1 = all_tem_HG[i][0]
        m1 = all_tem_HG[i][1]
        for j in range(N):
            n2 = all_tem_HG[j][0]
            m2 = all_tem_HG[j][1]
            knm_view[i][j] = k_nmnm(
                n1, m1, n2, m2,
                qx1, qy1, qx2, qy2,
                xgamma, ygamma,
                nr_out
            )

    ## Old (Finesse 2) style method
    #for n in range(nhoms):
    #    for m in range(nhoms):
    #        n1 = all_tem_HG[2 * n]
    #        m1 = all_tem_HG[2 * n + 1]
    #        n2 = all_tem_HG[2 * m]
    #        m2 = all_tem_HG[2 * m + 1]
    #        knm_view[n][m] = k_nmnm(
    #            n1, m1,
    #            n2, m2,
    #            qx1, qy1,
    #            qx2, qy2,
    #            xgamma, ygamma,
    #            nr_out
    #        )

    return knm

@cython.cdivision(True)
cpdef np.ndarray[complex_t, ndim=2] make_knm_matrix(
    complex_t qx1, complex_t qy1,
    complex_t qx2, complex_t qy2,
    double xgamma, double ygamma,
    double nr1, double nr2,
    int knm_dir,
    int[:, ::1] all_tem_HG
):
    if nr1 == 0:
        raise ValueError("refractive index nr1 zero in make_knm_matrix.")
    if nr2 == 0:
        raise ValueError("refractive index nr2 zero in make_knm_matrix.")
    # scaling for misalignment angles
    cdef double BETA_SCALE = 2.0
    if knm_dir == 1: # n1 -> n1 (reflection at port n1)
        return run_bayer_helms(
            qx1, qy1, qx2, qy2, BETA_SCALE * xgamma, BETA_SCALE * ygamma, nr1, all_tem_HG
        )
    elif knm_dir == 2: # n1 -> n2 (transmission from port n1 -> n2)
        gamma_factor = -(1 - nr1/nr2)
        return run_bayer_helms(
            qx1, qy1, qx2, qy2, gamma_factor * xgamma, gamma_factor * ygamma, nr2, all_tem_HG
        )
    elif knm_dir == 3: # n2 -> n1 (transmission from port n2 -> n1)
        gamma_factor = (1 - nr2/nr1)
        return run_bayer_helms(
            qx1, qy1, qx2, qy2, -gamma_factor * xgamma, gamma_factor * ygamma, nr1, all_tem_HG
        )
    else: # n2 -> n2 (reflection at port n2)
        return run_bayer_helms(
            qx1, qy1, qx2, qy2, BETA_SCALE * xgamma, -BETA_SCALE * ygamma, nr2, all_tem_HG
        )
