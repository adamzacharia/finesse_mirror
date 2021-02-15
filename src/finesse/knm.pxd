cimport numpy as np
from finesse.cymath.complex cimport complex_t, DenseZMatrix

cdef extern from "constants.h":
    double complex COMPLEX_0 # 0 + 0i
    double complex COMPLEX_1 # 1 + 0i
    double complex COMPLEX_I # 0 + 1i


cdef class KnmMatrix:
    cdef readonly:
        np.ndarray data
        str name

    cdef:
        complex_t[:, ::1] data_view
        DenseZMatrix mtx
        const int[:, ::1] modes_view

    cdef (Py_ssize_t, Py_ssize_t) field_indices_from(self, key)
    cdef complex_t coupling(self, int n1, int m1, int n2, int m2) nogil


cdef struct KnmWorkspace:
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
    complex_t ex
    # pre-calculated cos and sin phases for application
    # of imag part of E^(x) equation
    double ex_cos_phase
    double ex_sin_phase

    int cpow_cache_size
    # Integer power caches for each of {F, FS, X, XS}
    complex_t* F_pow_cache
    complex_t* FS_pow_cache
    complex_t* X_pow_cache
    complex_t* XS_pow_cache

cdef void knm_ws_init(
    KnmWorkspace* kws,
    complex_t q1,
    complex_t q2,
    double beta,
    double beta_factor,
    double nr,
    double lambda0,
    int maxtem,
    bint is_mismatch_changing=?,
    bint is_alignment_changing=?
) nogil
cdef void knm_ws_free(KnmWorkspace* kws) nogil

cdef bint knm_ws_is_changing(KnmWorkspace* kws) nogil
cdef void knm_ws_recompute(KnmWorkspace* kws, complex_t q1, complex_t q2, double beta) nogil
cdef void knm_ws_recompute_mismatch(KnmWorkspace* kws, complex_t q1, complex_t q2) nogil
cdef void knm_ws_recompute_misalignment(KnmWorkspace* kws, double beta) nogil


cdef complex_t rev_gouy(
    complex_t k,
    int n1, int m1, int n2, int m2,
    KnmWorkspace* kws_x, KnmWorkspace* kws_y,
) nogil

cdef complex_t S_g(KnmWorkspace* kws, int m1, int m2) nogil
cdef complex_t S_u(KnmWorkspace* kws, int m1, int m2) nogil

cdef complex_t k_mm(
    int m1, int m2,
    KnmWorkspace* kws,
) nogil

cdef complex_t k_nmnm(
    int n1, int m1,
    int n2, int m2,
    KnmWorkspace* kws_x, KnmWorkspace* kws_y,
) nogil

cdef void _bayer_helms_outer_loop(
    complex_t[:, ::1] out,
    const int[:, ::1] homs,
    KnmWorkspace* kws_x, KnmWorkspace* kws_y,
    Py_ssize_t outer_index,
    Py_ssize_t N
) nogil

# Below are the functions to be used in the compute_scattering_matrices
# functions of modal component cython extensions

cdef void compute_knm_matrix_bh(
    KnmWorkspace* kws_x, KnmWorkspace* kws_y,
    const int[:, ::1] homs,
    complex_t[:, ::1] out,
    int parallel=?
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
    const complex_t[:, ::1] knm_mat,
    const int[:, ::1] homs,
    KnmWorkspace* kws_x, KnmWorkspace* kws_y,
    complex_t[:, ::1] out
) nogil

cdef void knm_loss(
    const complex_t[:, ::1] knm_mat,
    double[::1] out
) nogil

cpdef make_unscaled_X_scatter_knm_matrix(int[:,::1] modes)
cpdef make_unscaled_Y_scatter_knm_matrix(int[:,::1] modes)