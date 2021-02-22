#cython: boundscheck=False, wraparound=False, initializedcheck=False

from libc.stdlib cimport calloc, free
from libc.string cimport memset

from cython.parallel import prange

cimport numpy as np
import numpy as np

from finesse.cymath.complex cimport carg, conj, creal, cimag, csqrt # Standard complex.h functions
from finesse.cymath.complex cimport ceq, inverse_unsafe, crotate, crotate2, cpow_re, cnorm
from finesse.cymath.math cimport exp, sqrt, cos, sin # Standard math.h functions
from finesse.cymath.math cimport factorial, msign, nmin, nmax
from finesse.cymath.gaussbeam cimport gouy, waist_size, z_q, z_R

from finesse.knm.matrix cimport KnmMatrix


### Python functions for computing Bayer-Helms coefficients and matrices ###
###            not associated with any component or workspace            ###

def compute_bayerhelms_coeff(
    qx1, qx2, qy1, qy2,
    double xgamma, double ygamma,
    int n1, int m1, int n2, int m2,
    double nr=1.0, double wavelength=1064e-9,
):
    """Computes the coupling coefficient, via Bayer-Helms :cite:`BayerHelms`,
    from mode (n1, m1) -> mode (n2, m2).

    .. note::

        Use :func:`.make_bayerhelms_matrix` to compute a scattering matrix of these
        coefficients rather than calling this function in a loop.

    Parameters
    ----------
    qx1 : :class:`.BeamParam` or complex
        Input beam parameter in the tangential plane.

    qx2 : :class:`.BeamParam` or complex
        Output beam parameter in the tangential plane.

    qy1 : :class:`.BeamParam` or complex
        Input beam parameter in the sagittal plane.

    qy2 : :class:`.BeamParam` or complex
        Output beam parameter in the sagittal plane.

    xgamma : float
        Misalignment angle in the tangential plane (in radians).

    ygamma : float
        Misalignment angle in the sagittal plane (in radians).

    n1 : int
        Input tangential mode index.

    m1 : int
        Input sagittal mode index.

    n2 : int
        Output tangential mode index.

    m2 : int
        Output sagittal mode index.

    nr : float, optional; default: 1.0
        Refractive index of the associated medium.

    wavelength : float, optional; default: 1064 nm
        Wavelength of the beam (in metres).

    Returns
    -------
    coeff : complex
        The complex coupling coefficient for the specified mode coupling.
    """
    cdef:
        KnmWorkspace kws_x
        KnmWorkspace kws_y
        int maxtem = nmax(n1 + m1, n2 + m2)

    knm_ws_init(&kws_x, qx1, qx2, xgamma, 1.0, nr, wavelength, maxtem)
    knm_ws_init(&kws_y, qy1, qy2, ygamma, 1.0, nr, wavelength, maxtem)

    cdef complex_t coeff = k_nmnm(n1, m1, n2, m2, &kws_x, &kws_y)

    knm_ws_free(&kws_x)
    knm_ws_free(&kws_y)

    return coeff


def make_bayerhelms_matrix(
    qx1, qx2, qy1, qy2,
    double xgamma, double ygamma,
    double nr=1.0, double wavelength=1064e-9,
    parallel="auto",
    **mode_selection_kwargs,
):
    """Constructs and computes a coupling coefficient scattering
    matrix using the Bayer-Helms :cite:`BayerHelms` analytic
    formalism.

    See the function :func:`.make_modes` for the arguments which
    should be passed via `mode_selection_kwargs`.

    Parameters
    ----------
    qx1 : :class:`.BeamParam` or complex
        Input beam parameter in the tangential plane.

    qx2 : :class:`.BeamParam` or complex
        Output beam parameter in the tangential plane.

    qy1 : :class:`.BeamParam` or complex
        Input beam parameter in the sagittal plane.

    qy2 : :class:`.BeamParam` or complex
        Output beam parameter in the sagittal plane.

    xgamma : float
        Misalignment angle in the tangential plane (in radians).

    ygamma : float
        Misalignment angle in the sagittal plane (in radians).

    nr : float, optional; default: 1.0
        Refractive index of the associated medium.

    wavelength : float, optional; default: 1064 nm
        Wavelength of the beam (in metres).

    parallel : str, optional; default: "auto"
        Whether to enable multi-threaded execution via OpenMP. Defaults
        to "auto" so that parallel execution occurs only when the number
        of modes is high enough. Options are "auto", "on" or "off". Any
        other value will result in falling back to default of "auto".

        Passing "on" means multi-threading is switched on regardless of
        the number of modes, whilst "off" enables only single-threaded
        execution.

    mode_selection_kwargs : keyword arguments
        See :func:`.make_modes`.

    Returns
    -------
    kmat : :class:`.KnmMatrix`
        The resulting scattering matrix as a :class:`.KnmMatrix` object.

    Examples
    --------
    See :ref:`arbitrary_scatter_matrices`.
    """
    from finesse.utilities.homs import make_modes

    cdef:
        KnmWorkspace kws_x
        KnmWorkspace kws_y

    modes = make_modes(**mode_selection_kwargs)
    cdef int[:, ::1] modes_view = modes
    cdef int maxtem = np.max(modes[:, 0] + modes[:, 1])

    cdef KnmMatrix kmat = KnmMatrix(modes_view)

    knm_ws_init(&kws_x, qx1, qx2, xgamma, 1.0, nr, wavelength, maxtem)
    knm_ws_init(&kws_y, qy1, qy2, ygamma, 1.0, nr, wavelength, maxtem)

    cdef int parallel_opt
    if parallel == "on":
        parallel_opt = 1
    elif parallel == "off":
        parallel_opt = -1
    else:
        parallel_opt = 0

    compute_knm_matrix_bh(&kws_x, &kws_y, modes_view, kmat.data_view, parallel_opt)

    knm_ws_free(&kws_x)
    knm_ws_free(&kws_y)

    return kmat


### Workspace for Bayer-Helms calculations ###

cdef void knm_ws_init(
    KnmWorkspace* kws,
    complex_t q1,
    complex_t q2,
    double beta,
    double beta_factor,
    double nr,
    double lambda0,
    int maxtem,
    bint is_mismatch_changing=True,
    bint is_alignment_changing=False
) nogil:
    kws.nr = nr
    kws.lambda0 = lambda0
    kws.beta_factor = beta_factor
    kws.is_mm_changing = is_mismatch_changing
    kws.is_alignment_changing = is_alignment_changing

    kws.cpow_cache_size = maxtem + 1
    kws.F_pow_cache = <complex_t*> calloc(kws.cpow_cache_size, sizeof(complex_t))
    kws.FS_pow_cache = <complex_t*> calloc(kws.cpow_cache_size, sizeof(complex_t))
    kws.X_pow_cache = <complex_t*> calloc(kws.cpow_cache_size, sizeof(complex_t))
    kws.XS_pow_cache = <complex_t*> calloc(kws.cpow_cache_size, sizeof(complex_t))

    # Compute all of the workspace parameters - i.e. both mismatch
    # and misalignment terms, as well as other quantities like the
    # Gouy phases of q1, q2 required for reverse Gouy operations
    knm_ws_recompute(kws, q1, q2, beta)

cdef void knm_ws_free(KnmWorkspace* kws) nogil:
    if kws.F_pow_cache != NULL: free(kws.F_pow_cache)
    if kws.FS_pow_cache != NULL: free(kws.FS_pow_cache)
    if kws.X_pow_cache != NULL: free(kws.X_pow_cache)
    if kws.XS_pow_cache != NULL: free(kws.XS_pow_cache)

cdef void knm_ws_reset_mm_cpow_caches(KnmWorkspace* kws) nogil:
    cdef Py_ssize_t i

    memset(kws.F_pow_cache, 0, kws.cpow_cache_size * sizeof(complex_t))
    memset(kws.FS_pow_cache, 0, kws.cpow_cache_size * sizeof(complex_t))
    kws.F_pow_cache[0] = 1.0 + 0.0j
    kws.FS_pow_cache[0] = 1.0 + 0.0j

    if not kws.matched:
        for i in range(1, kws.cpow_cache_size):
            kws.F_pow_cache[i] = kws.F * kws.F_pow_cache[i - 1]
            kws.FS_pow_cache[i] = kws.FS * kws.FS_pow_cache[i - 1]

cdef void knm_ws_reset_alignment_cpow_caches(KnmWorkspace* kws) nogil:
    cdef Py_ssize_t i

    memset(kws.X_pow_cache, 0, kws.cpow_cache_size * sizeof(complex_t))
    memset(kws.XS_pow_cache, 0, kws.cpow_cache_size * sizeof(complex_t))
    kws.X_pow_cache[0] = 1.0 + 0.0j
    kws.XS_pow_cache[0] = 1.0 + 0.0j

    if not kws.aligned:
        for i in range(1, kws.cpow_cache_size):
            kws.X_pow_cache[i] = kws.X * kws.X_pow_cache[i - 1]
            kws.XS_pow_cache[i] = kws.XS * kws.XS_pow_cache[i - 1]

cdef inline bint knm_ws_is_changing(KnmWorkspace* kws) nogil:
    return kws.is_mm_changing or kws.is_alignment_changing

cdef void knm_ws_recompute(KnmWorkspace* kws, complex_t q1, complex_t q2, double beta) nogil:
    knm_ws_recompute_mismatch(kws, q1, q2)
    knm_ws_recompute_misalignment(kws, beta)

cdef void knm_ws_recompute_mismatch(KnmWorkspace* kws, complex_t q1, complex_t q2) nogil:
    cdef:
        double zr
        complex_t K

    kws.q1 = q1
    kws.q2 = q2

    kws.gouy1 = gouy(q1)
    kws.gouy2 = gouy(q2)

    kws.matched = ceq(q1, q2)
    if kws.matched:
        kws.K_conj = COMPLEX_0
        kws.k1 = 1.0 + 0.0j
        kws.K0 = 0.0
        kws.FS = COMPLEX_0
        kws.F = COMPLEX_0
    else:
        zr = 1.0 / cimag(q2)

        # K is the mismatch parameter
        K = 0.5 * zr * ((cimag(q1) - cimag(q2)) + (creal(q1) - creal(q2)) * 1.0j)
        kws.K_conj = conj(K)
        # The X, XS variables contain a 1/sqrt(1+K*) factor, this
        # is computed here then applied to kws.X, kws.XS later
        kws.k1 = inverse_unsafe(csqrt(1.0 + kws.K_conj))
        kws.K0 = 2.0 * creal(K)

        kws.F = 0.5 * kws.K_conj
        kws.FS = 0.5 * K / (1.0 + kws.K0)

    knm_ws_reset_mm_cpow_caches(kws)

cdef void knm_ws_recompute_misalignment(KnmWorkspace* kws, double beta) nogil:
    cdef:
        double Theta, gg0, z2z0
        complex_t x1, x2

    kws.gamma = kws.beta_factor * beta
    kws.aligned = kws.gamma == 0.0
    if kws.aligned:
        kws.X = COMPLEX_0
        kws.XS = COMPLEX_0
        kws.ex = COMPLEX_0

        # These won't be used when system is aligned but here they
        # will be initialised to correct corresponding values in
        # case they get accessed accidentally at some point
        kws.ex_cos_phase = 1.0
        kws.ex_sin_phase = 0.0
    else:
        # TODO (sjr) The following should also include lateral displacement
        #            terms from Bayer-Helms (in X, XS, ex variables), see
        #            Issue #238 which tracks this

        # The divergence angle of the second mode
        Theta = waist_size(kws.q2, kws.nr, kws.lambda0) / z_R(kws.q2)
        # this gives the factor (gamma / w0) * zr
        gg0 = kws.gamma / Theta
        z2z0 = z_q(kws.q2) / z_R(kws.q2)

        x1 = z2z0 - 1.0j
        x2 = z2z0 + (1.0 + 2.0 * kws.K_conj) * 1.0j

        # Here we have X  = (gamma / w0) * zr * (z2 / zr +i*(1 + 2K*)) * 1/sqrt(1 + K*)
        #                 = (gamma / w0) * (z2 + i*zr*(1 + 2K*)) / sqrt(1 + K*)
        kws.X = gg0 * x2 * kws.k1
        # And Xbar = (gamma / w0) * zr * (z2 / zr - i) * 1/sqrt(1 + K*)
        #          = (z2 - i*zr) * (gamma / w0) / sqrt(1 + K*)
        kws.XS = gg0 * x1 * kws.k1
        # This is the exponent of the E^(x) equation seen in Bayer-Helms...
        kws.ex = 0.5 * kws.XS * kws.X

        # and these correspond to the imag term of E^(x)
        # i.e. exp(-ex) = exp(-Re(ex)) * exp(-i*Im(ex))
        #               = exp(-Re(ex)) * (cos(Im(ex)) - i*sin(Im(ex)))
        # we pre-calculate these for efficiency so that crotate2 can be used in k_mm
        kws.ex_cos_phase = cos(cimag(kws.ex))
        kws.ex_sin_phase = -sin(cimag(kws.ex))

    knm_ws_reset_alignment_cpow_caches(kws)


### Below are the functions to be used in the compute_scattering_matrices ###
###  function of KnmConnectorWorkspace, each is optimised to the extreme  ###

# TODO (sjr) If we change homs type in below funcs to const int* (i.e. use sim.model_data.homs_ptr
#            in the function calls), then we can store a function pointer of signature:
#               void (*bhelms_mtx_func)(KnmWorkspace*, KnmWorkspace*, const int*, complex_t*)
#            in KnmInfo struct. This would allow setting of which of the below to use in set_knm_info
#            rather than checking for zero_k00 and is_transmission each time in compute_scatter_matrices.

cdef void fast_compute_refl_knm_matrix_bh(
    KnmWorkspace* kws_x, KnmWorkspace* kws_y,
    const int[:, ::1] homs,
    complex_t* out,
    int parallel=0,
):
    """Compute a reflection Bayer-Helms scattering matrix in a very highly
    optimised way. Does a single pass over the matrix: computing
    the coupling coefficients, reverse Gouy phases in-place and flips sign
    of all odd couplings in sagittal plane.

    Uses a flat pointer to output matrix rather than memory-view such
    that KnmConnectorWorkspace.compute_scattering_matrices doesn't need
    to do any slow converting to memory-views from matrix pointers.
    """
    cdef:
        Py_ssize_t N = homs.shape[0]
        Py_ssize_t i

    if parallel == -1 or (not parallel and N < 50):
        for i in range(N):
            _fast_refl_bayer_helms_outer_loop(
                out, homs, kws_x, kws_y, i, N
            )
    else:
        for i in prange(N, nogil=True, schedule="static"):
            _fast_refl_bayer_helms_outer_loop(
                out, homs, kws_x, kws_y, i, N
            )

cdef void _fast_refl_bayer_helms_outer_loop(
    complex_t* out,
    const int[:, ::1] homs,
    KnmWorkspace* kws_x, KnmWorkspace* kws_y,
    Py_ssize_t outer_index,
    Py_ssize_t N
) nogil:
    """Reflection scatter matrix so we apply minus sign flip to
    odd sagittal modes here."""
    cdef:
        Py_ssize_t n1, n2, m1, m2
        Py_ssize_t i = outer_index
        Py_ssize_t j

        complex_t coeff

    n1 = homs[i][0]
    m1 = homs[i][1]
    for j in range(N):
        n2 = homs[j][0]
        m2 = homs[j][1]

        # Compute the coefficent per BH
        coeff = k_nmnm(n1, m1, n2, m2, kws_x, kws_y)
        # Reverse the Gouy phase in-place
        coeff = rev_gouy(coeff, n1, m1, n2, m2, kws_x, kws_y)

        if msign(n2) == -1:
            coeff *= -1

        out[j*N + i] = coeff

cdef void fast_compute_trns_knm_matrix_bh(
    KnmWorkspace* kws_x, KnmWorkspace* kws_y,
    const int[:, ::1] homs,
    complex_t* out,
    int parallel=0,
):
    """Compute a transmission Bayer-Helms scattering matrix in a very highly
    optimised way. Does a single pass over the matrix: computing
    the coupling coefficients and reverse Gouy phases in-place.

    Uses a flat pointer to output matrix rather than memory-view such
    that KnmConnectorWorkspace.compute_scattering_matrices doesn't need
    to do any slow converting to memory-views from matrix pointers.
    """
    cdef:
        Py_ssize_t N = homs.shape[0]
        Py_ssize_t i

    if parallel == -1 or (not parallel and N < 50):
        for i in range(N):
            _fast_trns_bayer_helms_outer_loop(
                out, homs, kws_x, kws_y, i, N
            )
    else:
        for i in prange(N, nogil=True, schedule="static"):
            _fast_trns_bayer_helms_outer_loop(
                out, homs, kws_x, kws_y, i, N
            )

cdef void _fast_trns_bayer_helms_outer_loop(
    complex_t* out,
    const int[:, ::1] homs,
    KnmWorkspace* kws_x, KnmWorkspace* kws_y,
    Py_ssize_t outer_index,
    Py_ssize_t N
) nogil:
    """Transmission scatter matrix so no minus sign flip for odd
    sagittal modes."""
    cdef:
        Py_ssize_t n1, n2, m1, m2
        Py_ssize_t i = outer_index
        Py_ssize_t j

        complex_t coeff

    n1 = homs[i][0]
    m1 = homs[i][1]
    for j in range(N):
        n2 = homs[j][0]
        m2 = homs[j][1]

        # Compute the coefficent per BH
        coeff = k_nmnm(n1, m1, n2, m2, kws_x, kws_y)
        # Reverse the Gouy phase in-place
        coeff = rev_gouy(coeff, n1, m1, n2, m2, kws_x, kws_y)

        out[j*N + i] = coeff

cdef void fast_compute_refl_knm_matrix_bh__k00_zeroed(
    KnmWorkspace* kws_x, KnmWorkspace* kws_y,
    const int[:, ::1] homs,
    complex_t* out,
    int parallel=0,
):
    """Compute a reflection Bayer-Helms scattering matrix in a very highly
    optimised way. Does a single pass over the matrix: computing
    the coupling coefficients, reverse Gouy phases in-place, zeroes
    the phase of the k0000 coeff and flips sign of all odd couplings
    in sagittal plane.

    Uses a flat pointer to output matrix rather than memory-view such
    that KnmConnectorWorkspace.compute_scattering_matrices doesn't need
    to do any slow converting to memory-views from matrix pointers.
    """
    cdef:
        Py_ssize_t N = homs.shape[0]
        Py_ssize_t i

        complex_t k00 = k_nmnm(0, 0, 0, 0, kws_x, kws_y)
        double phase_k00 = carg(rev_gouy(k00, 0, 0, 0, 0, kws_x, kws_y))
        double cph = cos(phase_k00)
        double sph = -sin(phase_k00)

    if parallel == -1 or (not parallel and N < 50):
        for i in range(N):
            _fast_refl_bayer_helms_outer_loop__k00_zeroed(
                out, homs, kws_x, kws_y, cph, sph, i, N
            )
    else:
        for i in prange(N, nogil=True, schedule="static"):
            _fast_refl_bayer_helms_outer_loop__k00_zeroed(
                out, homs, kws_x, kws_y, cph, sph, i, N
            )

cdef void _fast_refl_bayer_helms_outer_loop__k00_zeroed(
    complex_t* out,
    const int[:, ::1] homs,
    KnmWorkspace* kws_x, KnmWorkspace* kws_y,
    double cph, double sph,
    Py_ssize_t outer_index,
    Py_ssize_t N
) nogil:
    """Reflection scatter matrix so we apply minus sign flip to
    odd sagittal modes here."""
    cdef:
        Py_ssize_t n1, n2, m1, m2
        Py_ssize_t i = outer_index
        Py_ssize_t j

        complex_t coeff

    n1 = homs[i][0]
    m1 = homs[i][1]
    for j in range(N):
        n2 = homs[j][0]
        m2 = homs[j][1]

        # Compute the coefficent per BH
        coeff = k_nmnm(n1, m1, n2, m2, kws_x, kws_y)
        # Reverse the Gouy phase in-place
        coeff = rev_gouy(coeff, n1, m1, n2, m2, kws_x, kws_y)
        # Rotate the coefficient by the negative phase of k0000
        coeff = crotate2(coeff, cph, sph)

        if msign(n2) == -1:
            coeff *= -1

        out[j*N + i] = coeff

cdef void fast_compute_trns_knm_matrix_bh__k00_zeroed(
    KnmWorkspace* kws_x, KnmWorkspace* kws_y,
    const int[:, ::1] homs,
    complex_t* out,
    int parallel=0,
):
    """Compute a transmission Bayer-Helms scattering matrix in a very highly
    optimised way. Does a single pass over the matrix: computing
    the coupling coefficients, reverse Gouy phases in-place and zeroes
    the phase of the k0000 coeff.

    Uses a flat pointer to output matrix rather than memory-view such
    that KnmConnectorWorkspace.compute_scattering_matrices doesn't need
    to do any slow converting to memory-views from matrix pointers.
    """
    cdef:
        Py_ssize_t N = homs.shape[0]
        Py_ssize_t i

        complex_t k00 = k_nmnm(0, 0, 0, 0, kws_x, kws_y)
        double phase_k00 = carg(rev_gouy(k00, 0, 0, 0, 0, kws_x, kws_y))
        double cph = cos(phase_k00)
        double sph = -sin(phase_k00)

    # Single-threaded execution when parallelisation is
    # explicitly turned off or number of modes less than
    # threshold if running in auto-parallel mode
    if parallel == -1 or (not parallel and N < 50):
        for i in range(N):
            _fast_trns_bayer_helms_outer_loop__k00_zeroed(
                out, homs, kws_x, kws_y, cph, sph, i, N
            )
    # And multi-threaded if parallelisation explicitly
    # switched on or number of modes is greater than threshold
    # if running in auto-parallel mode
    else:
        for i in prange(N, nogil=True, schedule="static"):
            _fast_trns_bayer_helms_outer_loop__k00_zeroed(
                out, homs, kws_x, kws_y, cph, sph, i, N
            )

cdef void _fast_trns_bayer_helms_outer_loop__k00_zeroed(
    complex_t* out,
    const int[:, ::1] homs,
    KnmWorkspace* kws_x, KnmWorkspace* kws_y,
    double cph, double sph,
    Py_ssize_t outer_index,
    Py_ssize_t N
) nogil:
    """Transmission scatter matrix so no minus sign flip for odd
    sagittal modes."""
    cdef:
        Py_ssize_t n1, n2, m1, m2
        Py_ssize_t i = outer_index
        Py_ssize_t j

        complex_t coeff

    n1 = homs[i][0]
    m1 = homs[i][1]
    for j in range(N):
        n2 = homs[j][0]
        m2 = homs[j][1]

        # Compute the coefficent per BH
        coeff = k_nmnm(n1, m1, n2, m2, kws_x, kws_y)
        # Reverse the Gouy phase in-place
        coeff = rev_gouy(coeff, n1, m1, n2, m2, kws_x, kws_y)
        # Rotate the coefficient by the negative phase of k0000
        coeff = crotate2(coeff, cph, sph)

        out[j*N + i] = coeff


### Function for computing BH matrix with no modifications. ###
### The modification functions are defined separately here. ###


cdef void compute_knm_matrix_bh(
    KnmWorkspace* kws_x, KnmWorkspace* kws_y,
    const int[:, ::1] homs,
    complex_t[:, ::1] out,
    int parallel=0,
):
    """Compute a Bayer-Helms scattering matrix."""
    cdef:
        Py_ssize_t N = homs.shape[0]
        Py_ssize_t i

    # Single-threaded execution when parallelisation is
    # explicitly turned off or number of modes less than
    # threshold if running in auto-parallel mode
    if parallel == -1 or (not parallel and N < 50):
        for i in range(N):
            _bayer_helms_outer_loop(out, homs, kws_x, kws_y, i, N)
    # And multi-threaded if parallelisation explicitly
    # switched on or number of modes is greater than threshold
    # if running in auto-parallel mode
    else:
        for i in prange(N, nogil=True, schedule="static"):
            _bayer_helms_outer_loop(out, homs, kws_x, kws_y, i, N)

cdef void _bayer_helms_outer_loop(
    complex_t[:, ::1] out,
    const int[:, ::1] homs,
    KnmWorkspace* kws_x, KnmWorkspace* kws_y,
    Py_ssize_t outer_index,
    Py_ssize_t N
) nogil:
    cdef:
        Py_ssize_t n1, n2, m1, m2
        Py_ssize_t i = outer_index
        Py_ssize_t j

    n1 = homs[i][0]
    m1 = homs[i][1]
    for j in range(N):
        n2 = homs[j][0]
        m2 = homs[j][1]
        out[j][i] = k_nmnm(
            n1, m1, n2, m2, kws_x, kws_y
        )

cdef void zero_tem00_phase(
    const complex_t[:, ::1] knm_mat,
    complex_t[:, ::1] out
) nogil:
    """Rotates all coupling coefficients in the matrix `knm_mat`
    by the phase of the zeroth (00 -> 00) coupling coefficient.

    This has the effect of zeroing the phase of the 00 -> 00 coupling
    coefficient, resulting in cavities being resonant for the 00 mode
    by default if this function (along with zeroing of space Gouy phase
    for 00 mode) is applied."""
    cdef:
        Py_ssize_t i, j
        Py_ssize_t N = knm_mat.shape[0]
        double phase_k0000 = carg(knm_mat[0][0])
        double cph = cos(phase_k0000)
        double sph = -sin(phase_k0000)

    for i in range(N):
        for j in range(N):
            out[i][j] = crotate2(knm_mat[i][j], cph, sph)


cdef void flip_odd_horizontal(
    const complex_t[:, ::1] knm_mat,
    const int[:, ::1] homs,
    complex_t[:, ::1] out
) nogil:
    """Flips the sign of all odd couplings in the sagittal plane."""
    cdef:
        Py_ssize_t i, j
        int n2
        Py_ssize_t N = knm_mat.shape[0]

    for i in range(N):
        for j in range(N):
            n2 = homs[j][0]

            if msign(n2) == -1:
                out[j][i] = -knm_mat[j][i]


cdef void reverse_gouy_phases(
    const complex_t[:, ::1] knm_mat,
    const int[:, ::1] homs,
    KnmWorkspace* kws_x, KnmWorkspace* kws_y,
    complex_t[:, ::1] out
) nogil:
    """
    Adjust the phase of all coupling coefficients in the matrix `knm_mat` with
    respect to the Gouy phases.

    This is required for :math:`k_{nmn'm'}` calculations because in Finesse the Gouy phase
    is added explicitly to the amplitude coefficients in a :class:`.Space` whereas
    the coupling coefficients are derived using a formula in which the Gouy phase
    resides in the equation for the spatial profile.
    """
    cdef:
        Py_ssize_t i, j
        int n1, m1, n2, m2
        Py_ssize_t N = knm_mat.shape[0]

    for i in range(N):
        n1 = homs[i][0]
        m1 = homs[i][1]
        for j in range(N):
            n2 = homs[j][0]
            m2 = homs[j][1]

            out[j][i] = rev_gouy(
                knm_mat[j][i],
                n1, m1, n2, m2,
                kws_x, kws_y,
            )

cdef complex_t rev_gouy(
    complex_t k,
    int n1, int m1, int n2, int m2,
    KnmWorkspace* kws_x, KnmWorkspace* kws_y,
) nogil:
    cdef:
        double phase1, phase2

    phase1 = (n1 + 0.5) * kws_x.gouy1 + (m1 + 0.5) * kws_y.gouy1
    phase2 = (n2 + 0.5) * kws_x.gouy2 + (m2 + 0.5) * kws_y.gouy2

    return crotate(k, phase2 - phase1)

# TODO (sjr) Move this elsewhere
cdef void knm_loss(
    const complex_t[:, ::1] knm_mat,
    double[::1] out
) nogil:
    """Computes total scattering losses from each mode (n, m)
    to all mode couplings."""
    cdef:
        Py_ssize_t i, j
        Py_ssize_t N = knm_mat.shape[0]

    for i in range(N):
        for j in range(N):
            out[i] -= cnorm(knm_mat[j][i])


### The functions for computing the coefficients themselves ###

cdef complex_t k_nmnm(
    int n1, int m1,
    int n2, int m2,
    KnmWorkspace* kws_x, KnmWorkspace* kws_y,
) nogil:
    cdef:
        complex_t z1, z2

    if kws_x.aligned and kws_y.aligned:
        if kws_x.matched and kws_y.matched:
            if n1 == n2 and m1 == m2:
                return 1.0 + 0.0j
            else:
                return 0.0 + 0.0j

    z1 = k_mm(n1, n2, kws_x)
    z2 = k_mm(m1, m2, kws_y)

    return z1 * z2

cdef complex_t k_mm(
    int m1, int m2,
    KnmWorkspace* kws,
) nogil:
    cdef:
        double out1
        complex_t out2
        complex_t sg, su

    out1 = msign(m2)
    if kws.matched:
        out2 = sqrt(factorial(m1) * factorial(m2))
    else:
        out2 = (
            cpow_re(1.0 + kws.K_conj, 0.5 * (-m1 - m2 -1)) *
            sqrt(factorial(m1) * factorial(m2) * (1 + kws.K0)**(m1 + 0.5))
        )

    sg = S_g(kws, m1, m2)
    su = S_u(kws, m1, m2)

    if kws.aligned:
        return out1 * out2 * (sg - su)

    # See comments at end of knm_ws_recompute_mismatch for description
    return out1 * exp(-creal(kws.ex)) * crotate2(
        out2 * (sg - su), kws.ex_cos_phase, kws.ex_sin_phase
    )

cdef complex_t S_g(KnmWorkspace* kws, int m1, int m2) nogil:
    cdef:
        int s1, s2
        complex_t z, z1, z2
        complex_t nom1, nom2
        double denom1, denom2
        int i, j, k # loop indices

        complex_t X = kws.X
        complex_t XS = kws.XS
        complex_t F = kws.F
        complex_t FS = kws.FS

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
    for i in range(1 + s1):
        for j in range(1 + s2):
            nom1 = kws.XS_pow_cache[m1 - 2 * i] * kws.X_pow_cache[m2 - 2 * j]
            if nom1 == COMPLEX_0:
                continue

            denom1 = (
                factorial(m1 - 2 * i) *
                factorial(m2 - 2 * j)
            )
            z1 = nom1 * msign(i) / denom1
            z2 = COMPLEX_0
            for k in range(1 + nmin(i , j)):
                nom2 = kws.FS_pow_cache[i - k] * kws.F_pow_cache[j - k]
                if nom2 == COMPLEX_0:
                    continue

                denom2 = (
                    factorial(2 * k) *
                    factorial(i - k) *
                    factorial(j - k)
                )
                z2 += nom2 * msign(k) / denom2

            z += z1 * z2

    return z

cdef complex_t S_u(KnmWorkspace* kws, int m1, int m2) nogil:
    cdef:
        int s3, s4
        complex_t z, z1, z2
        complex_t nom1, nom2
        double denom1, denom2
        int i, j, k # loop indices

        complex_t X = kws.X
        complex_t XS = kws.XS
        complex_t F = kws.F
        complex_t FS = kws.FS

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
        if m2 % 2: # m2 odd -> (m2 -1) even
            s4 = int((m2 - 1) / 2)
        else:
            s4 = int((m2 - 2) / 2)

    z = COMPLEX_0
    for i in range(1 + s3):
        for j in range(1 + s4):
            nom1 = kws.XS_pow_cache[m1 - 2 * i - 1] * kws.X_pow_cache[m2 - 2 * j - 1]
            if nom1 == COMPLEX_0:
                continue

            denom1 = factorial(m1 - 2 * i - 1) * factorial(m2 - 2 * j - 1)
            z1 = nom1 * msign(i) / denom1
            z2 = COMPLEX_0
            for k in range(1 + nmin(i, j)):
                nom2 = kws.FS_pow_cache[i - k] * kws.F_pow_cache[j - k]
                if nom2 == COMPLEX_0:
                    continue

                denom2 = (
                    factorial(2 * k + 1) *
                    factorial(i - k) *
                    factorial(j - k)
                )
                z2 += nom2 * msign(k) / denom2

            z += z1 * z2

    return z
