"""Hello-Vinet equations for thermal lenses in cylindrical mirrors.

Equations all based on:

    Jean-Yves Vinet, "On Special Optical Modes and Thermal Issues in
    Advanced Gravitational Wave Interferometric Detectors"
    Living Review 2009
"""

from scipy.optimize.cython_optimize cimport brentq
from scipy.special import jv, j0, eval_genlaguerre, eval_laguerre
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


def get_p_n_s(a, w, n, m, chi, eta_n_s, eta_n_s_sq):
    """Returns beam intensity overlap coefficients.
    """
    y_0_s = eta_n_s_sq[0,:] * w**2/ (8*a*a) # Eq 3.37
    L_n = eval_laguerre(n, y_0_s)
    L_n_m = eval_laguerre(n+m, y_0_s)
    p_0_s = eta_n_s_sq[0,:] / (chi*chi + eta_n_s_sq[0,:]) / j0(eta_n_s[0,:])**2 * np.exp(-y_0_s) * L_n * L_n_m # Eq 3.33
    return p_0_s # only handle n=0 at the moment


def substrate_temperatures(r, z, a, h, w, material, epsilon_bulk, epsilon_coat, T_ext=300, n_max=1, s_max=50, n=0, m=0):
    assert(n==0 and m==0)
    assert(n_max == 1)
    ns = np.arange(n_max)
    sigma_f = 5.6710e-8 # stefan boltzmann
    K = material.kappa
    emissivity = material.emiss
    dndT = material.dndT
    chi = 4 * emissivity * sigma_f * T_ext**3 * a / K

    eta_n_s = zeros_of_xjn_1_chi_jn(chi, n_max, s_max, 1e-14)
    eta_n_s_sq = eta_n_s**2
    Jn_k_ns_r_a = jv(ns, (eta_n_s[ np.newaxis,:, :] * r[:, np.newaxis])/ a)
    eta_n_s_z_a = z[:, np.newaxis, np.newaxis] * eta_n_s[np.newaxis,:,:] / a # Eq 3.18 shape = (z, n_max, s_max)

    p_n_s = get_p_n_s(a, w, n, m, chi, eta_n_s, eta_n_s_sq)

    gamma_n_s = eta_n_s * h / (2*a)
    sinh_gamma = np.sinh(gamma_n_s)
    cosh_gamma = np.cosh(gamma_n_s)
    d1_n_s = eta_n_s * sinh_gamma + chi * cosh_gamma # Eq 3.19
    d2_n_s = eta_n_s * cosh_gamma + chi * sinh_gamma # Eq 3.19

    cosh_d1 = np.cosh(eta_n_s_z_a)/d1_n_s
    sinh_d2 = np.sinh(eta_n_s_z_a)/d2_n_s

    # Assumes that 1W is absorbed so needs to be scaled by user
    T_coat_n_s_z = epsilon_coat / (2*np.pi*K*a) * p_n_s * (cosh_d1 - sinh_d2) # Eq 3.20
    #                                                              ^ ± sets which face heating is on
    T_bulk_n_s_z = epsilon_bulk * p_n_s / (np.pi * K * eta_n_s_sq) * (1 - chi * cosh_d1) # Eq 3.25

    return (
        (T_coat_n_s_z * Jn_k_ns_r_a).sum(2),
        (T_bulk_n_s_z * Jn_k_ns_r_a).sum(2)
    )


def thermal_lenses(r, a, h, w, material, epsilon_bulk, epsilon_coat, T_ext=300, n_max=1, s_max=50, n=0, m=0):
    assert(n==0 and m==0)
    assert(n_max == 1)
    ns = np.arange(n_max)
    sigma_f = 5.6710e-8 # stefan boltzmann
    K = material.kappa
    emissivity = material.emiss
    dndT = material.dndT
    chi = 4 * emissivity * sigma_f * T_ext**3 * a / K

    eta_n_s = zeros_of_xjn_1_chi_jn(chi, n_max, s_max, 1e-14)
    eta_n_s_sq = eta_n_s**2
    gamma_n_s = eta_n_s * h / (2*a)
    p_n_s = get_p_n_s(a, w, n, m, chi, eta_n_s, eta_n_s_sq)

    sinh_gamma = np.sinh(gamma_n_s)
    cosh_gamma = np.cosh(gamma_n_s)
    d1_n_s = eta_n_s * sinh_gamma + chi * cosh_gamma # Eq 3.19

    sinh_gamma_d1 = sinh_gamma/d1_n_s
    # no idea why k_n_s is used in the eqution in manuscript
    Jn_k_ns_r_a = jv(ns, (eta_n_s[ np.newaxis,:, :] * r[:, np.newaxis])/ a)

    # Assumes that 1W is absorbed so needs to be scaled by user
    Z_coat = dndT * epsilon_coat / (np.pi * K) * (p_n_s / eta_n_s * sinh_gamma_d1 * Jn_k_ns_r_a).sum((0,2)) # Eq 3.41
    # Typo in 3.42 p_s should be p_n_s I assume
    Z_bulk = dndT * epsilon_bulk * h / (np.pi*K) * (p_n_s / eta_n_s_sq * (1 - 2 * chi * a / (eta_n_s*h) * sinh_gamma_d1) * Jn_k_ns_r_a).sum((0,2)) # Eq 3.42

    return Z_coat, Z_bulk
