from finesse.cymath.complex cimport complex_t
from finesse.cymath.gaussbeam cimport beam_param


cdef struct unm_workspace:
    double k
    double w0x
    double w0y
    double gouyx
    double gouyy
    double root2_on_wx
    double root2_on_wy
    complex_t inv_qx
    complex_t inv_qy
    complex_t xgauss_exponent
    complex_t ygauss_exponent
    complex_t z1x
    complex_t z1y
    complex_t z2x
    complex_t z2y
    # Used when n, m specified in unm_ws_init so that more
    # optimised fixed mode index calculations can be performed
    int n, m
    complex_t xpre_factor
    complex_t ypre_factor


cdef class HGModeWorkspace:
    cdef public int n, m

    cdef readonly:
        complex_t qx, qy
        double nr
        double lambda0

        bint is_astigmatic

    cdef unm_workspace uws

    cpdef set_values(self, qx=?, qy=?, nr=?, lambda0=?)

    cpdef u_n(self, x, complex_t[::1] out=?)
    cpdef u_m(self, y, complex_t[::1] out=?)
    cpdef u_nm(self, x, y, out=?)


cdef void unm_ws_init_from_bp(
    unm_workspace* uws,
    const beam_param* qx,
    const beam_param* qy,
    int* n=?,
    int* m=?,
)

cdef void unm_ws_init(
    unm_workspace* uws,
    complex_t qx,
    complex_t qy,
    double nr,
    double lambda0,
    int* n=?,
    int* m=?
) nogil

cdef complex_t u_nm(int n, int m, double x, double y, unm_workspace* upd) nogil
cdef complex_t u_nmconst(double x, double y, unm_workspace* upd) nogil

cdef complex_t u_n(int n, double x, unm_workspace* upd) nogil
cdef complex_t u_nconst(double x, unm_workspace* upd) nogil

cdef complex_t u_m(int m, double y, unm_workspace* upd) nogil
cdef complex_t u_mconst(double y, unm_workspace* upd) nogil


cpdef Py_ssize_t field_index(int n, int m, const int[:, ::1] homs) nogil
cpdef bint in_mask(int n, int m, const int[:, ::1] mask) nogil
