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

cdef extern from "../constants.h":
    long double PI
    double TWO_ON_PI_QRT # (2/pi)^{1/4}
    double ROOT2


cdef UnmPrecomputedData cache_unm_params(
    complex_t qx,
    complex_t qy,
    double nr,
    double lambda0
) nogil:
    cdef:
        UnmPrecomputedData upd
        double zrx = cimag(qx)
        double zry

    upd.k = 2.0 * PI / lambda0 * nr
    upd.w0x = waist_size(qx, nr, lambda0)
    upd.gouyx = gouy(qx)
    upd.root2_on_wx = ROOT2 / beam_size(qx, nr, lambda0)
    upd.inv_qx = inverse_unsafe(qx)
    upd.z1x = csqrt((0.0 + zrx * 1j) / qx)
    upd.z2x = csqrt((0.0 + zrx * 1j) * conj(qx) / ((0.0 - zrx * 1j) * qx))

    # equality quicker than square-roots and inverses so
    # do check for astigmatism first
    if ceq(qx, qy):
        upd.w0y = upd.w0x
        upd.gouyy = upd.gouyx
        upd.root2_on_wy = upd.root2_on_wx
        upd.inv_qy = upd.inv_qx
        upd.z1y = upd.z1x
        upd.z2y = upd.z2x
    else:
        zry = cimag(qy)
        upd.w0y = waist_size(qy, nr, lambda0)
        upd.gouyy = gouy(qy)
        upd.root2_on_wy = ROOT2 / beam_size(qy, nr, lambda0)
        upd.inv_qy = inverse_unsafe(qy)
        upd.z1y = csqrt((0.0 + zry * 1j) / qy)
        upd.z2y = csqrt((0.0 + zry * 1j) * conj(qy) / ((0.0 - zry * 1j) * qy))

    return upd


cdef inline complex_t u_nm(int n, int m, double x, double y, UnmPrecomputedData* upd) nogil:
    cdef:
        complex_t zx, zy

    zx = u_n(n, x, upd)
    zy = u_m(m, y, upd)

    return zx * zy


cdef inline complex_t u_n(int n, double x, UnmPrecomputedData* upd) nogil:
    return u_single_plane(
        n, x, upd.k, upd.w0x, upd.root2_on_wx, upd.inv_qx, upd.z1x, upd.z2x
    )


cdef inline complex_t u_m(int m, double y, UnmPrecomputedData* upd) nogil:
    return u_single_plane(
        m, y, upd.k, upd.w0y, upd.root2_on_wy, upd.inv_qy, upd.z1y, upd.z2y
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


cdef Py_ssize_t field_index(int n, int m, const int[:, ::1] homs) nogil:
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


cdef bint in_mask(int n, int m, const int[:, ::1] mask) nogil:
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
