from finesse.cymath.complex cimport complex_t


cdef struct UnmPrecomputedData:
    double k
    double w0x
    double w0y
    double gouyx
    double gouyy
    double root2_on_wx
    double root2_on_wy
    complex_t inv_qx
    complex_t inv_qy
    complex_t z1x
    complex_t z1y
    complex_t z2x
    complex_t z2y


cdef UnmPrecomputedData cache_unm_params(
    complex_t qx,
    complex_t qy,
    double nr,
    double lambda0
) nogil

cdef complex_t u_nm(int n, int m, double x, double y, UnmPrecomputedData* upd) nogil
cdef complex_t u_n(int n, double x, UnmPrecomputedData* upd) nogil
cdef complex_t u_m(int m, double y, UnmPrecomputedData* upd) nogil
cdef complex_t u_single_plane(
    int n, double x, double k,
    double w0, double root2_on_w,
    complex_t inv_q,
    complex_t z1, complex_t z2
) nogil

cpdef Py_ssize_t field_index(int n, int m, const int[:, ::1] homs) nogil
cpdef bint in_mask(int n, int m, const int[:, ::1] mask) nogil
