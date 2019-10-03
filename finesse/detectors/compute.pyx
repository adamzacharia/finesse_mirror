#cython: boundscheck=False, wraparound=False, initializedcheck=False

from finesse.cmath.cmath cimport conj
from finesse.cmath.cmath cimport sqrt
from finesse.cmath cimport complex_t # type: np.complex128_t (i.e. double complex)
from finesse.cmath cimport Math # namespace of common mathematical routines
from finesse.cmath cimport ComplexMath # namespace of complex mathematical routines
from finesse.cmath cimport Gaussian # namespace of Gaussian beam routines

cdef extern from "../constants.h":
    double complex COMPLEX_0 # 0 + 0i

cpdef complex_t pixel_output(
    DC, node, double[::1] freqs, int[:, ::1] homs, complex_t qx, complex_t qy,
    double x, double y,
    double nr, double lambda0,
    bint zero_tem00_gouy, f=None
):
    cdef:
        int n, m
        Py_ssize_t freq_idx, field_idx
        double freq
        double given_freq
        complex_t at
        complex_t z_ij = COMPLEX_0
        double phase
        double inv_root2 = 1.0 / sqrt(2.0)
        Py_ssize_t Nfreqs = freqs.shape[0]
        Py_ssize_t Nfields = homs.shape[0]

    if f is not None:
        given_freq = <double>f

        for freq_idx in range(Nfreqs):
            freq = freqs[freq_idx]
            if Math.float_eq(freq, given_freq):
                at = COMPLEX_0
                for field_idx in range(Nfields):
                    n = homs[field_idx][0]
                    m = homs[field_idx][1]

                    if zero_tem00_gouy:
                        phase = n * Gaussian.gouy(qx) + m * Gaussian.gouy(qy)
                    else:
                        phase = (n + 0.5) * Gaussian.gouy(qx) + (m + 0.5) * Gaussian.gouy(qy)

                    at += (
                        ComplexMath.u_nm(n, m, qx, qy, x, y, nr, lambda0)
                        * ComplexMath.rotate(
                            DC.get_DC_out(node, freq_idx, field_idx), -phase
                        )
                        * inv_root2
                    )

                z_ij += at

    else:
        at = COMPLEX_0
        for freq_idx in range(Nfreqs):
            for field_idx in range(Nfields):
                n = homs[field_idx][0]
                m = homs[field_idx][1]

                if zero_tem00_gouy:
                    phase = n * Gaussian.gouy(qx) + m * Gaussian.gouy(qy)
                else:
                    phase = (n + 0.5) * Gaussian.gouy(qx) + (m + 0.5) * Gaussian.gouy(qy)

                at += (
                    ComplexMath.u_nm(n, m, qx, qy, x, y, nr, lambda0)
                    * ComplexMath.rotate(
                        DC.get_DC_out(node, freq_idx, field_idx), -phase
                    )
                    * inv_root2
                )

            z_ij += at * conj(at)

    return z_ij

# TODO (sjr) call pixel_output in ccd_output to remove code duplication, need to take
#            care with how f arg is handled
def ccd_output(
    DC, node, double[::1] freqs, int[:, ::1] homs, complex_t qx, complex_t qy, double nr,
    double lambda0, double[::1] x, double[::1] y, bint zero_tem00_gouy, complex_t[:, ::1] out,
    f=None
):
    """
    ccd_output(DC, node, freqs, homs, qx, qy, nr, lambda0, x, y, zero_tem00_gouy, out, f)

    Computes the output image on a CCD at a specified `node` with the given `x` and `y`
    co-ordinate arrays.
    """
    cdef:
        int n, m
        Py_ssize_t freq_idx, field_idx, i, j
        double freq
        double given_freq
        complex_t at
        complex_t z_ij = COMPLEX_0
        double phase
        double xval, yval
        double inv_root2 = 1.0 / sqrt(2.0)
        Py_ssize_t Nfreqs = freqs.shape[0]
        Py_ssize_t Nfields = homs.shape[0]
        Py_ssize_t Npts = x.shape[0]

    if f is not None:
        given_freq = <double>f
        for i in range(Npts):
            xval = x[i]
            for j in range(Npts):
                z_ij = COMPLEX_0
                yval = y[j]
                for freq_idx in range(Nfreqs):
                    freq = freqs[freq_idx]
                    if Math.float_eq(freq, given_freq):
                        at = COMPLEX_0
                        for field_idx in range(Nfields):
                            n = homs[field_idx][0]
                            m = homs[field_idx][1]

                            if zero_tem00_gouy:
                                phase = n * Gaussian.gouy(qx) + m * Gaussian.gouy(qy)
                            else:
                                phase = (n + 0.5) * Gaussian.gouy(qx) + (m + 0.5) * Gaussian.gouy(qy)

                            at += (
                                ComplexMath.u_nm(n, m, qx, qy, xval, yval, nr, lambda0)
                                * ComplexMath.rotate(
                                    DC.get_DC_out(node, freq_idx, field_idx), -phase
                                )
                                * inv_root2
                            )

                        z_ij += at

                out[j][i] = z_ij
    else:
        for i in range(Npts):
            xval = x[i]
            for j in range(Npts):
                yval = y[j]
                z_ij = COMPLEX_0
                at = COMPLEX_0
                for freq_idx in range(Nfreqs):
                    for field_idx in range(Nfields):
                        n = homs[field_idx][0]
                        m = homs[field_idx][1]

                        if zero_tem00_gouy:
                            phase = n * Gaussian.gouy(qx) + m * Gaussian.gouy(qy)
                        else:
                            phase = (n + 0.5) * Gaussian.gouy(qx) + (m + 0.5) * Gaussian.gouy(qy)

                        at += (
                            ComplexMath.u_nm(n, m, qx, qy, xval, yval, nr, lambda0)
                            * ComplexMath.rotate(
                                DC.get_DC_out(node, freq_idx, field_idx), -phase
                            )
                            * inv_root2
                        )

                    z_ij += at * conj(at)

                out[i][j] = z_ij
