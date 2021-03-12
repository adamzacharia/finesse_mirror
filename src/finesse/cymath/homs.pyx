#cython: boundscheck=False, wraparound=False, initializedcheck=False


from finesse.cymath.complex cimport complex_t, inverse_unsafe, ceq, cpow_re, crotate
from finesse.cymath.gaussbeam cimport waist_size, beam_size, gouy
from finesse.cymath.math cimport factorial, hermite

cdef extern from "complex.h" nogil:
    double cimag(double complex z)
    double creal(double complex z)
    double complex csqrt(double complex z)
    double complex conj(double complex z)

cdef extern from "math.h" nogil:
    double exp(double arg)
    double sqrt(double arg)

cdef extern from "constants.h":
    long double PI
    double TWO_ON_PI_QRT # (2/pi)^{1/4}
    double ROOT2


cdef void unm_ws_init(
    unm_workspace* uws,
    complex_t qx,
    complex_t qy,
    double nr,
    double lambda0
) nogil:
    cdef:
        double zrx = cimag(qx)
        double zry

    uws.k = 2.0 * PI / lambda0 * nr
    uws.w0x = waist_size(qx, nr, lambda0)
    uws.gouyx = gouy(qx)
    uws.root2_on_wx = ROOT2 / beam_size(qx, nr, lambda0)
    uws.inv_qx = inverse_unsafe(qx)
    uws.z1x = csqrt((0.0 + zrx * 1j) / qx)
    uws.z2x = csqrt((0.0 + zrx * 1j) * conj(qx) / ((0.0 - zrx * 1j) * qx))

    # equality quicker than square-roots and inverses so
    # do check for astigmatism first
    if ceq(qx, qy):
        uws.w0y = uws.w0x
        uws.gouyy = uws.gouyx
        uws.root2_on_wy = uws.root2_on_wx
        uws.inv_qy = uws.inv_qx
        uws.z1y = uws.z1x
        uws.z2y = uws.z2x
    else:
        zry = cimag(qy)
        uws.w0y = waist_size(qy, nr, lambda0)
        uws.gouyy = gouy(qy)
        uws.root2_on_wy = ROOT2 / beam_size(qy, nr, lambda0)
        uws.inv_qy = inverse_unsafe(qy)
        uws.z1y = csqrt((0.0 + zry * 1j) / qy)
        uws.z2y = csqrt((0.0 + zry * 1j) * conj(qy) / ((0.0 - zry * 1j) * qy))


cdef complex_t u_nm(int n, int m, double x, double y, unm_workspace* uws) nogil:
    cdef:
        complex_t zx, zy

    zx = u_n(n, x, uws)
    zy = u_m(m, y, uws)

    return zx * zy


cdef complex_t u_n(int n, double x, unm_workspace* uws) nogil:
    return u_single_plane(
        n, x, uws.k, uws.w0x, uws.root2_on_wx, uws.inv_qx, uws.z1x, uws.z2x
    )


cdef complex_t u_m(int m, double y, unm_workspace* uws) nogil:
    return u_single_plane(
        m, y, uws.k, uws.w0y, uws.root2_on_wy, uws.inv_qy, uws.z1y, uws.z2y
    )


cdef complex_t u_single_plane(
    int n, double x, double k,
    double w0, double root2_on_w,
    complex_t inv_q,
    complex_t z1, complex_t z2
) nogil:
    cdef:
        double factor
        complex_t z3, phase

    phase = -0.5 * k * x * x * inv_q

    factor = (
        TWO_ON_PI_QRT / sqrt(2**n * factorial(n) * w0)
        * hermite(n, root2_on_w * x)
        * exp(-1.0 * cimag(phase))
    )

    z3 = z1 * cpow_re(z2, n)

    return factor * crotate(z3, creal(phase))


cpdef Py_ssize_t field_index(int n, int m, const int[:, ::1] homs) nogil:
    cdef:
        Py_ssize_t i
        Py_ssize_t N = homs.shape[0]
        int ni, mi

    for i in range(N):
        ni = homs[i][0]
        mi = homs[i][1]

        if ni == n and mi == m:
            return i

    # if mode not found return size of homs array
    return N


cpdef bint in_mask(int n, int m, const int[:, ::1] mask) nogil:
    cdef:
        Py_ssize_t i
        Py_ssize_t Nmasks = mask.shape[0]
        int n_mask, m_mask

    for i in range(Nmasks):
        n_mask = mask[i][0]
        m_mask = mask[i][1]

        if n_mask == n and m_mask == m:
            return True

    return False
