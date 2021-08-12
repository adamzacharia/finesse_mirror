"""Hello-Vinet equations for thermal lenses in cylindrical mirrors.

Equations all based on:

    Jean-Yves Vinet, "On Special Optical Modes and Thermal Issues in
    Advanced Gravitational Wave Interferometric Detectors"
    Living Review 2009
"""

from scipy.optimize.cython_optimize cimport brentq
from scipy.special.cython_special cimport jv
import numpy as np
cimport numpy as np

cdef extern from "constants.h":
    double SIGMA_F

cdef struct f_args:
    double chi
    int n

# find solutions of f eq 3.11
cdef double f(double x, void *args):
    cdef f_args *fargs = <f_args*>args
    return x * jv(fargs.n + 1, x) - fargs.chi * jv(fargs.n, x)


cpdef zeros_of_xjn_1_chi_jn(double chi, int n_max, int s_max, double accuracy):
    """Compute the roots of the equation

    .. math::
        x j_(n+1)(x) - chi j_n(x) = 0

    which is used in the Hello-Vinet thermal equations.

    Parameters
    ----------
    chi : float
        Reduced radiation constant
    n_max : int
        Max bessel order to compute up to
    s_max : int
        Max number of zeros to compute
    accuracy : double
        absolute error on zero finding brentq algorithm

    Returns
    -------
    eta_n_s : array_like
        Array of s_max zeros for the n_max bessel functions

    Notes
    -----
    This is based on the calculations in [1]. The zeros of this function
    are used in multiple calculations throughout the text.

    This algorithm finds the first two zeros of the 0th order bessel function
    then from there assumes the next zero is approximately the difference between
    the last two further away.

    For higher order bessels, the zeros are always between the zeros of n-1 zeros
    which can be used as bounds for root finding.

    .. [1] Jean-Yves Vinet, "On Special Optical Modes and Thermal Issues in
        Advanced Gravitational Wave Interferometric Detectors"
        Living Review 2009
    """
    cdef:
        Py_ssize_t n, s
        double dx = 0
        f_args args

    if chi == 0:
        raise RuntimeError("Chi should be > 0")

    args.chi = chi
    args.n = 0

    cdef double[:,::1] zeros = np.zeros((n_max, s_max), dtype=np.float64)
    # Depedning on the value of chi
    # first zero is always between 0 and first zero of j0 (plus a little)
    zeros[0, 0] = brentq(f, 1e-6, 2.4048+0.2, <f_args *> &args, accuracy, 0, 10000, NULL)
    # next zero will be between this and the second zero of j1
    zeros[0, 1] = brentq(f, zeros[0, 0]+1e-3, 7.0156-0.1, <f_args *> &args, accuracy, 0, 10000, NULL)

    for s in range(2, s_max):
        # after the first few zeros, the rest are relatively consistently separated
        # by just using the previous difference between the zeros, as the bessels
        # start acting sinusoidally, eventually this just tends to pi separation
        # between the zeros
        dx = zeros[0, s-1]-zeros[0, s-2]
        # factors 0.8 and 1.2 are just experimentally chosen, works for small and large chi
        # values ok
        zeros[0, s] = brentq(f, zeros[0, s-1]+0.7*dx, zeros[0, s-1]+1.3*dx, <f_args *> &args, accuracy, 0, 10000, NULL)
    # zeros of n+1 are always between the zeros of n
    for n in range(1, n_max):
        args.n = n
        for s in range(s_max-1):
            zeros[n, s] = brentq(f, zeros[n-1, s], zeros[n-1, s+1], <f_args *> &args, accuracy, 0, 10000, NULL)
        # Get final zero
        s += 1
        dx = zeros[n-1, s] - zeros[n-1, s-1]
        zeros[n, s] = brentq(f, zeros[n-1, s], zeros[n-1, s]+dx, <f_args *> &args, accuracy, 0, 10000, NULL)

    return np.asarray(zeros)
