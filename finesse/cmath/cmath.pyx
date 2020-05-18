#cython: boundscheck=False, wraparound=False, initializedcheck=False

"""Fast C functions for common mathematical routines
used across all the various Cython extensions of Finesse.

**This pure Cython extension is for those working on their own
Cython extensions for Finesse only. There are no Python functions
exposed by this sub-module, users of Finesse can safely ignore
this extension.**

.. note::
    **For developers:**

    The functions in this extension are to be used by the Cython extensions
    of Finesse, as they are optimised C-based functions only - no Python API
    is exposed.

    If a function you are writing requires exposure to Python such that it can be
    called from the non-Cython parts of Finesse, then use :mod:`finesse.utilities.maths`.

    See :ref:`cython_guide` for further details.
"""

cimport numpy as np

cdef extern from "complex.h" nogil:
    double cabs(double complex z)
    double carg(double complex z)
    double complex cexp(double complex z)
    double complex clog(double complex z)
    double cimag(double complex z)
    double creal(double complex z)
    double complex csqrt(double complex z)
    double complex conj(double complex z)

cdef extern from "math.h" nogil:
    double atan2(double y, double x)
    double cos(double arg)
    double exp(double arg)
    double fabs(double arg)
    double fmax(double x, double y)
    double log(double x)
    double sin(double arg)
    double sqrt(double arg)
    double asin(double arg)
    int isfinite(float arg)

#ctypedef fused real_numeric_t: # non-complex numeric type
#    short
#    int
#    long
#    float
#    double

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


cdef double NATLOGS_N[101]
cdef int NATLOG_MAX = 0


cdef class ComplexMath:
    """A namespace of functions for complex mathematical routines."""
    @staticmethod
    cdef double norm(double complex z) nogil:
        return creal(z) * creal(z) + cimag(z) * cimag(z)

    @staticmethod
    cdef bint eq(complex_t z1, complex_t z2) nogil:
        cdef:
            double maximum
            int re = 0
            int im = 0

        maximum = fmax(
            fmax(fabs(creal(z1)), fabs(creal(z2))),
            fmax(fabs(cimag(z1)), fabs(cimag(z2)))
        )

        if maximum < 1e-13: return True

        if creal(z1) == 0.0 and creal(z2) == 0.0:
            re = 1
        else:
            re = fabs(creal(z1) - creal(z2)) / maximum < 1e-13

        if cimag(z1) == 0.0 and cimag(z2) == 0.0:
            im = 1
        else:
            im = fabs(cimag(z1) - cimag(z2)) / maximum < 1e-13

        return re & im

    @staticmethod
    cdef complex_t pow(complex_t z, double n) nogil:
        if n == 0.0:
            return COMPLEX_1

        if z == COMPLEX_0:
            return COMPLEX_0

        if n == 1.0:
            return z

        return cexp(n * clog(z))

    @staticmethod
    cdef complex_t pow_cached(complex_t z, int n, complex_t* cache, int* m) nogil:
        cdef:
            Py_ssize_t i

        if n <= m[0]:
            return cache[n]

        if n > 100:
            return ComplexMath.pow(z, n)

        for i in range(1 + m[0], 1 + n):
            cache[i] = z * cache[i - 1]

        m[0] = n

        return cache[n]

    @staticmethod
    cdef int inverse(complex_t* res, complex_t z) except -1:
        cdef double inv_abs_sqd_z

        if ComplexMath.eq(z, COMPLEX_0):
            raise ValueError("Complex division by zero.")

        inv_abs_sqd_z = 1.0 / ComplexMath.norm(z)

        res[0] = creal(z) * inv_abs_sqd_z - 1.0j * cimag(z) * inv_abs_sqd_z
        return 0

    @staticmethod
    cdef complex_t inverse_unsafe(complex_t z) nogil:
        cdef double inv_abs_sqd_z = 1.0 / ComplexMath.norm(z)

        return creal(z) * inv_abs_sqd_z - 1.0j * cimag(z) * inv_abs_sqd_z

    @staticmethod
    cdef complex_t rotate(complex_t z, double ph) nogil:
        cdef:
            double cph = cos(ph)
            double sph = sin(ph)

        return ComplexMath.rotate2(z, cph, sph)

    @staticmethod
    cdef complex_t rotate2(complex_t z, double cph, double sph) nogil:
        cdef:
            double zre = creal(z)
            double zim = cimag(z)

        return zre * cph - zim * sph + 1j * (zre * sph + zim * cph)

    @staticmethod
    cdef void outer(complex_t[::1] x, complex_t[::1] y, complex_t[:, ::1] out) nogil:
        cdef:
            Py_ssize_t i, j
            Py_ssize_t N = x.shape[0]
            Py_ssize_t M = y.shape[0]

        for i in range(N):
            out[i][j] = COMPLEX_0
            for j in range(M):
                out[i][j] += x[i] * y[j]


cdef class Gaussian:
    """A namespace of functions for Gaussian beam physics."""
    @staticmethod
    cdef double gouy(complex_t q) nogil:
        return atan2(creal(q), cimag(q))

    @staticmethod
    cdef double w0_size(complex_t q, double nr, double lambda0) nogil:
        return sqrt(lambda0 * cimag(q) / (PI * nr))

    @staticmethod
    cdef double w_size(complex_t q, double nr, double lambda0) nogil:
        return cabs(q) * sqrt(lambda0 / (nr * PI * cimag(q)))

    @staticmethod
    cdef double z_q(complex_t q) nogil:
        return creal(q)

    @staticmethod
    cdef double z_R(complex_t q) nogil:
        return cimag(q)

    @staticmethod
    cdef complex_t transform_q(
        const double[:, ::1] M,
        complex_t q1,
        double nr1,
        double nr2
    ) nogil:
        cdef:
            complex_t q1_factor = q1 / nr1

        return nr2 * (M[0][0] * q1_factor + M[0][1]) / (M[1][0] * q1_factor + M[1][1])


cdef class HOM:
    @staticmethod
    cdef UnmPrecomputedData pre_compute_geometries(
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
        upd.w0x = Gaussian.w0_size(qx, nr, lambda0)
        upd.gouyx = Gaussian.gouy(qx)
        upd.root2_on_wx = ROOT2 / Gaussian.w_size(qx, nr, lambda0)
        upd.inv_qx = ComplexMath.inverse_unsafe(qx)
        upd.z1x = csqrt((0.0 + zrx * 1j) / qx)
        upd.z2x = csqrt((0.0 + zrx * 1j) * conj(qx) / ((0.0 - zrx * 1j) * qx))

        # equality quicker than square-roots and inverses so
        # do check for astigmatism first
        if ComplexMath.eq(qx, qy):
            upd.w0y = upd.w0x
            upd.gouyy = upd.gouyx
            upd.root2_on_wy = upd.root2_on_wx
            upd.inv_qy = upd.inv_qx
            upd.z1y = upd.z1x
            upd.z2y = upd.z2x
        else:
            zry = cimag(qy)
            upd.w0y = Gaussian.w0_size(qy, nr, lambda0)
            upd.gouyy = Gaussian.gouy(qy)
            upd.root2_on_wy = ROOT2 / Gaussian.w_size(qy, nr, lambda0)
            upd.inv_qy = ComplexMath.inverse_unsafe(qy)
            upd.z1y = csqrt((0.0 + zry * 1j) / qy)
            upd.z2y = csqrt((0.0 + zry * 1j) * conj(qy) / ((0.0 - zry * 1j) * qy))

        return upd

    @staticmethod
    cdef complex_t u_nm(int n, int m, double x, double y, UnmPrecomputedData* upd) nogil:
        cdef:
            complex_t zx, zy

        zx = HOM.u_n(n, x, upd)
        zy = HOM.u_m(m, y, upd)

        return zx * zy

    @staticmethod
    cdef complex_t u_n(int n, double x, UnmPrecomputedData* upd) nogil:
        return HOM.u_single_plane(
            n, x, upd.k, upd.w0x, upd.root2_on_wx, upd.inv_qx, upd.z1x, upd.z2x
        )

    @staticmethod
    cdef complex_t u_m(int m, double y, UnmPrecomputedData* upd) nogil:
        return HOM.u_single_plane(
            m, y, upd.k, upd.w0y, upd.root2_on_wy, upd.inv_qy, upd.z1y, upd.z2y
        )

    @staticmethod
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
            TWO_ON_PI_QRT / sqrt(2**n * Math.factorial(n) * w0)
            * Math.hermite(n, root2_on_w * x)
            * exp(-1.0 * cimag(phase))
        )

        z3 = z1 * ComplexMath.pow(z2, n)

        return factor * ComplexMath.rotate(z3, creal(phase))

    @staticmethod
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

    @staticmethod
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


cdef class Math:
    """A namespace of functions for non-complex mathematical routines."""
    @staticmethod
    cdef double degrees(double x) nogil:
        return x * 180.0 / PI

    @staticmethod
    cdef double radians(double x) nogil:
        return x * PI / 180.0

    @staticmethod
    cdef double factorial(int n) nogil:
        cdef int i

        global NATLOGS_N
        global NATLOG_MAX

        if n <= NATLOG_MAX:
            return exp(NATLOGS_N[n])

        for i in range(NATLOG_MAX + 1, n + 1):
            NATLOGS_N[i] = NATLOGS_N[i - 1] + log(i)

        NATLOG_MAX = n

        return exp(NATLOGS_N[n])

    @staticmethod
    cdef double msign(int n) nogil:
        return -1.0 if n % 2 else 1.0

    @staticmethod
    cdef int nmin(int n, int m) nogil:
        return n if n < m else m

    @staticmethod
    cdef bint float_eq(double x, double y) nogil:
        if x == 0.0 and y == 0.0:
            return 1
        else:
            return fabs(x - y) / fmax(fabs(x), fabs(y)) < 1e-13

    @staticmethod
    cdef double hermite(int n, double x) nogil:
        if n == 0:
            return (1.0)
        if n == 1:
            return (2.0 * x)
        if n == 2:
            return (4.0 * x * x - 2.0)
        if n == 3:
            return (8.0 * x * x * x - 12.0 * x)
        if n == 4:
            return (16.0 * x * x * x * x - 48.0 * x * x + 12.0)
        if n == 5:
            return (32.0 * x * x * x * x * x - 160.0 * x * x * x + 120.0 * x)
        if n == 6:
            return (64.0 * x * x * x * x * x * x - 480.0 * x * x * x * x + 720.0 * x * x - 120.0)
        if n == 7:
            return (128.0 * x**7 - 1344.0 * x * x * x * x * x + 3360.0 * x * x * x -
                    1680.0 * x)
        if n == 8:
            return (256.0 * x**8 - 3584.0 * x * x * x * x * x * x + 13440.0 * x * x * x * x
                    - 13440.0 * x * x + 1680.0)
        if n == 9:
            return (512.0 * x**9 - 9216.0 * x**7 + 48384.0 * x * x * x * x * x
                    - 80640.0 * x * x * x + 30240.0 * x)
        if n == 10:
            return (1024.0 * x**10 - 23040.0 * x**8 + 161280.0 * x * x * x * x * x * x
                    - 403200.0 * x * x * x * x + 302400.0 * x * x - 30240.0)
        if n == 11:
            return (2048.0 * x**11 - - 56320.0 * x**9 + 506880.0 * x**7 - 1774080.0 * x * x * x * x * x
                    + 2217600.0 * x * x * x - 665280.0 * x)
        if n == 12:
            return (4096.0 * x**12 - 135168.0 * x**10 + 1520640.0 * x**8 - 7096320.0 * x * x * x * x * x * x
                    + 13305600.0 * x * x * x * x - 7983360.0 * x*x + 665280.0)
        if n == 13:
            return (8192.0 * x**13 - 319488.0 * x**11 + 4392960.0 * x**9 - 26357760.0 * x**7
                    + 69189120.0 * x * x * x * x * x - 69189120.0 * x * x * x + 17297280.0 * x)
        if n == 14:
            return (16384.0 * x**14 - 745472.0 * x**12 + 12300288.0 * x**10 - 92252160.0 * x**8
                    + 322882560.0 * x * x * x * x * x * x - 484323840.0 * x * x * x * x + 242161920.0 * x*x - 17297280.0)
        if n == 15:
            return (32768.0 * x**15 - 1720320.0 * x**13 + 33546240.0 * x**11
                    - 307507200.0 * x**9 + 1383782400.0 * x**7 - 2905943040.0 * x * x * x * x * x
                    + 2421619200.0 * x * x * x - 518918400.0 * x)
        if n == 16:
            return (65536.0 * x**16 - 3932160.0 * x**14 + 89456640.0 * x**12 - 984023040.0 * x**10
                    + 5535129600.0 * x**8 - 15498362880.0 * x * x * x * x * x * x + 19372953600.0 * x * x * x * x
                    - 8302694400.0 * x*x + 518918400.0)
        if n == 17:
            return (131072.0 * x**17 - 8912896.0 * x**15 + 233963520.0 * x**13 - 3041525760.0 * x**11
                    + 20910489600.0 * x**9 - 75277762560.0 * x**7 + 131736084480.0 * x * x * x * x * x
                    - 94097203200.0 * x * x * x + 17643225600.0 * x)
        if n == 18:
            return (262144.0 * x**18 - 20054016.0 * x**16 + 601620480.0 * x**14  -9124577280.0 * x**12
                    + 75277762560.0 * x**10 - 338749931520.0 * x**8 + 790416506880.0 * x * x * x * x * x * x
                    - 846874828800.0 * x * x * x * x + 317578060800.0 * x*x - 17643225600.0)
        if n == 19:
            return (524288.0 * x**19 - 44826624.0 * x**17 + 1524105216.0 * x**15 - 26671841280.0 * x**13
                    + 260050452480.0 * x**11 - 1430277488640.0 * x**9 + 4290832465920.0 * x**7 -
                    6436248698880.0 * x * x * x * x * x + 4022655436800.0 * x * x * x - 670442572800.0 * x)
        if n == 20:
            return (1048576.0 * x**20 - 99614720.0 * x**18 + 3810263040.0 * x**16 - 76205260800.0 * x**14
                    + 866834841600.0 * x**12 - 5721109954560.0 * x**10 + 21454162329600.0 * x**8
                    - 42908324659200.0 * x * x * x * x * x * x + 40226554368000.0 * x * x * x * x - 13408851456000.0 * x*x + 670442572800.0)

        return (2 * x * Math.hermite(n - 1, x) - 2 * (n - 1) * Math.hermite(n - 2, x))
