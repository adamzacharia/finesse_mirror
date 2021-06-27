from finesse.cymath.complex cimport complex_t

cdef extern from "constants.h":
    double complex COMPLEX_0 # 0 + 0i
    double complex COMPLEX_1 # 1 + 0i
    double complex COMPLEX_I # 0 + 1i

### Workspace for Bayer-Helms calculations ###

cdef struct knm_bh_workspace:
    bint matched
    bint aligned
    bint is_mm_changing
    bint is_alignment_changing

    # Beam parameters for coupling from basis q1 -> q2
    complex_t q1
    complex_t q2
    # Factor that applies to a tilt angle which yields
    # the actual misalignment angle gamma
    double beta_factor
    # Misalignment angle between the two systems
    double gamma
    # Factor that applies to a tranversal shift which then
    # yields the actual displacement delta
    double delta_factor
    # Tranversal displacement between the two frames
    double delta

    double nr
    double lambda0

    # The Gouy phases of q1 and q2, respectively. These are
    # used in the reverse Gouy calculations.
    double gouy1
    double gouy2

    # The following are mismatch parameters and dependencies
    complex_t K_conj
    complex_t k1
    double K0
    complex_t F
    complex_t FS

    # These contain the misaligment parameters
    complex_t X
    complex_t XS
    double ex # equal to exp(-Re{0.5 X XS})
    # pre-calculated cos and sin phases for application
    # of imag part of E^(x) equation
    double ex_cos_phase
    double ex_sin_phase

    # Size of the below caches, equal to 1 + maxtem where
    # maxtem is highest order mode included
    int pow_cache_size
    ## NOTE (sjr) For information (and assurance that they are not RAM intensive),
    ##            total memory footprint of below caches is:
    ##              Nbytes = 64 (maxtem + 1) + 8 (maxtem + 1) + 16 (2 maxtem + 1)
    ##                     = 104 maxtem + 88
    ##            A mirror workspace contains 8 knm_bh_workspace instances giving
    ##              Nbytes_m = 832 maxtem + 704
    ##            e.g. maxtem = 10 gives Nbytes_m = 9024 ~ 9 KB
    ##              -> so a file with 10 mirrors would yield ~ 90 KB of these caches
    # Integer power caches for each of {F, FS, X, XS}
    complex_t* F_pow_cache
    complex_t* FS_pow_cache
    complex_t* X_pow_cache
    complex_t* XS_pow_cache
    # Cache for (1 + K0)^{n/2 + 1/4}
    double* K0_plus1_pow_cache
    # Finally, cache for (1 + K*)^{-(n + n' + 1) / 2}
    # of size 2 maxtem + 1 (i.e. 2 pow_cache_size - 1)
    complex_t* K_conj_plus1_pow_cache

cdef void knm_bh_ws_init(
    knm_bh_workspace* kws,
    complex_t q1,
    complex_t q2,
    double beta,
    double beta_factor,
    double delta,
    double delta_factor,
    double nr,
    double lambda0,
    int maxtem,
    bint is_mismatch_changing=?,
    bint is_alignment_changing=?
) nogil
cdef void knm_bh_ws_free(knm_bh_workspace* kws) nogil

cdef bint knm_bh_ws_is_changing(const knm_bh_workspace* kws) nogil
cdef void knm_bh_ws_recompute(knm_bh_workspace* kws, complex_t q1, complex_t q2, double beta, double delta) nogil
cdef void knm_bh_ws_recompute_mismatch(knm_bh_workspace* kws, complex_t q1, complex_t q2) nogil
cdef void knm_bh_ws_recompute_misalignment(knm_bh_workspace* kws, double beta, double delta) nogil


### Below are the functions to be used in the compute_scattering_matrices ###
###  function of KnmConnectorWorkspace, each is optimised to the extreme  ###

cdef void fast_compute_refl_knm_matrix_bh__k00_zeroed(
    const knm_bh_workspace* kws_x, const knm_bh_workspace* kws_y,
    const int* homs,
    complex_t* out,
    Py_ssize_t Nhoms,
    int nthreads,
)

cdef void fast_compute_trns_knm_matrix_bh__k00_zeroed(
    const knm_bh_workspace* kws_x, const knm_bh_workspace* kws_y,
    const int* homs,
    complex_t* out,
    Py_ssize_t Nhoms,
    int nthreads,
)

cdef void fast_compute_refl_knm_matrix_bh(
    const knm_bh_workspace* kws_x, const knm_bh_workspace* kws_y,
    const int* homs,
    complex_t* out,
    Py_ssize_t Nhoms,
    int nthreads,
)

cdef void fast_compute_trns_knm_matrix_bh(
    const knm_bh_workspace* kws_x, const knm_bh_workspace* kws_y,
    const int* homs,
    complex_t* out,
    Py_ssize_t Nhoms,
    int nthreads,
)

### Function for computing BH matrix with no modifications. ###
### The modification functions are defined separately here. ###

cdef void compute_knm_matrix_bh(
    const knm_bh_workspace* kws_x, const knm_bh_workspace* kws_y,
    const int[:, ::1] homs,
    complex_t[:, ::1] out,
    bint parallel=?
)

cdef void zero_tem00_phase(
    const complex_t[:, ::1] knm_mat,
    complex_t[:, ::1] out
) nogil

cdef void flip_odd_horizontal(
    const complex_t[:, ::1] knm_mat,
    const int[:, ::1] homs,
    complex_t[:, ::1] out
) nogil

cdef void reverse_gouy_phases(
    const knm_bh_workspace* kws_x, const knm_bh_workspace* kws_y,
    const complex_t[:, ::1] knm_mat,
    const int[:, ::1] homs,
    complex_t[:, ::1] out
) nogil
