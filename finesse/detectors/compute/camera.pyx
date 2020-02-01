#cython: boundscheck=False, wraparound=False, initializedcheck=False

from cython.parallel import prange

cimport numpy as np
import numpy as np

from finesse.cmath.cmath cimport conj
from finesse.cmath.cmath cimport sqrt
from finesse.cmath cimport complex_t
from finesse.cmath cimport Math
from finesse.cmath cimport ComplexMath
from finesse.cmath cimport Gaussian

from finesse.simulations.base cimport BaseSimulation

cdef extern from "../../constants.h":
    double complex COMPLEX_0

cdef complex_t monochromatic_beam_pixel(
    BaseSimulation DC, Py_ssize_t node_id,
    double [::1] freqs, int[:, ::1] homs,
    complex_t qx, complex_t qy,
    double x, double y,
    double f,
    double nr, double lambda0,
    bint zero_tem00_gouy
) nogil:
    cdef:
        int n, m
        Py_ssize_t freq_idx, field_idx
        double freq
        complex_t at
        complex_t z_ij = COMPLEX_0
        double phase
        double inv_root2 = 1.0 / sqrt(2.0)
        Py_ssize_t Nfreqs = freqs.shape[0]
        Py_ssize_t Nfields = homs.shape[0]

    for freq_idx in range(Nfreqs):
        freq = freqs[freq_idx]
        if Math.float_eq(freq, f):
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
                        DC.get_DC_out_fast(node_id, freq_idx, field_idx), -phase
                    )
                    * inv_root2
                )

            z_ij += at

    return z_ij

cdef complex_t spectral_beam_pixel(
    BaseSimulation DC, Py_ssize_t node_id,
    double [::1] freqs, int[:, ::1] homs,
    complex_t qx, complex_t qy,
    double x, double y,
    double nr, double lambda0,
    bint zero_tem00_gouy
) nogil:
    cdef:
        int n, m
        Py_ssize_t freq_idx, field_idx
        complex_t at = COMPLEX_0
        complex_t z_ij = COMPLEX_0
        double phase
        double inv_root2 = 1.0 / sqrt(2.0)
        Py_ssize_t Nfreqs = freqs.shape[0]
        Py_ssize_t Nfields = homs.shape[0]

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
                    DC.get_DC_out_fast(node_id, freq_idx, field_idx), -phase
                )
                * inv_root2
            )

        z_ij += at * conj(at)

    return z_ij

def pixel_output(
    BaseSimulation DC, Py_ssize_t node_id,
    double[::1] freqs, int[:, ::1] homs,
    complex_t qx, complex_t qy,
    double x, double y,
    double nr, double lambda0,
    bint zero_tem00_gouy, f=None
):
    """
    Computes a single pixel, at the specified `x` and `y` positions, of the image
    of a beam.

    Parameters
    ----------
    DC : BaseSimulation
        The simulation handle.

    node_id : int
        Index / ID of the node to compute the image at.

    freqs : array-like
        Array of frequency values in the simulation.

    homs : : np.ndarray
        Array of HG modes included in the simulation, formatted as
        `[(n0, m0), (n1, m1), ...]`.

    qx : complex
        Beam parameter at the node, in the tangential plane.

    qy : complex
        Beam parameter at the node, in the sagittal plane.

    x : double
        Position of pixel in x-dimension.

    y : double
        Position of pixel in y-dimension.

    nr : double
        Refractive index of the associated space attached to the node.

    lambda0 : double
        Default wavelength of the model.

    zero_tem00_gouy : bool
        Flag indicating whether to to zero the phase of TEM00.

    f : double, optional
        Probing frequency. Defaults to `None` such that the image pixel
        is computed over all frequencies.
    """
    cdef double given_freq

    if f is not None:
        given_freq = <double>f
        return monochromatic_beam_pixel(
            DC, node_id, freqs, homs, qx, qy, x, y, given_freq,
            nr, lambda0, zero_tem00_gouy
        )

    else:
        return spectral_beam_pixel(
            DC, node_id, freqs, homs, qx, qy, x, y,
            nr, lambda0, zero_tem00_gouy
        )


def line_output(
    BaseSimulation DC, Py_ssize_t node_id,
    double[::1] freqs, int[:, ::1] homs,
    complex_t qx, complex_t qy,
    double nr, double lambda0,
    double[::1] line, double const_coord,
    unicode direction,
    bint zero_tem00_gouy,
    f=None,
    complex_t[::1] out=None
):
    cdef:
        Py_ssize_t i
        double given_freq
        double xval, yval
        Py_ssize_t Npts = line.shape[0]
        bint scan_x = direction == 'x'

        np.ndarray[complex_t, ndim=1] scan_line
        bint make_new = out is None

    if make_new:
        scan_line = np.zeros(Npts, dtype=np.complex128)
        out = scan_line

    if f is not None:
        given_freq = <double>f
        for i in prange(Npts, nogil=True):
            if scan_x:
                xval = line[i]
                yval = const_coord
            else:
                xval = const_coord
                yval = line[i]

            out[i] = monochromatic_beam_pixel(
                DC, node_id, freqs, homs, qx, qy, xval, yval, given_freq,
                nr, lambda0, zero_tem00_gouy
            )
    else:
        for i in prange(Npts, nogil=True):
            if scan_x:
                xval = line[i]
                yval = const_coord
            else:
                xval = const_coord
                yval = line[i]

            out[i] = spectral_beam_pixel(
                DC, node_id, freqs, homs, qx, qy, xval, yval,
                nr, lambda0, zero_tem00_gouy
            )

    return out.base


def ccd_output(
    BaseSimulation DC, Py_ssize_t node_id,
    double[::1] freqs, int[:, ::1] homs,
    complex_t qx, complex_t qy,
    double nr, double lambda0,
    double[::1] x, double[::1] y,
    bint zero_tem00_gouy,
    f=None,
    complex_t[:, ::1] out=None
):
    """
    Computes the output image on a CCD at a specified node with the given `x` and `y`
    co-ordinate arrays.

    Parameters
    ----------
    DC : BaseSimulation
        The simulation handle.

    node_id : int
        Index / ID of the node to compute the image at.

    freqs : array-like
        Array of frequency values in the simulation.

    homs : : np.ndarray
        Array of HG modes included in the simulation, formatted as
        `[(n0, m0), (n1, m1), ...]`.

    qx : complex
        Beam parameter at the node, in the tangential plane.

    qy : complex
        Beam parameter at the node, in the sagittal plane.

    nr : double
        Refractive index of the associated space attached to the node.

    lambda0 : double
        Default wavelength of the model.

    x : array-like
        Array of x co-ordinates for image data.

    y : array-like
        Array of y co-ordinates for image data.

    zero_tem00_gouy : bool
        Flag indicating whether to to zero the phase of TEM00.

    out : array-like
        Array in which to store the output image data.

    f : double, optional
        Probing frequency. Defaults to `None` such that the image
        is computed over all frequencies.
    """
    cdef:
        Py_ssize_t i, j
        double given_freq
        double xval, yval
        Py_ssize_t Npts = x.shape[0]

        np.ndarray[complex_t, ndim=2] image
        bint make_new = out is None

    if make_new:
        image = np.zeros((Npts, Npts), dtype=np.complex128)
        out = image

    if f is not None:
        given_freq = <double>f
        for i in prange(Npts, nogil=True):
            xval = x[i]
            for j in range(Npts):
                yval = y[j]

                out[j][i] = monochromatic_beam_pixel(
                    DC, node_id, freqs, homs, qx, qy, xval, yval, given_freq,
                    nr, lambda0, zero_tem00_gouy
                )
    else:
        for i in prange(Npts, nogil=True):
            xval = x[i]
            for j in range(Npts):
                yval = y[j]

                out[j][i] = spectral_beam_pixel(
                    DC, node_id, freqs, homs, qx, qy, xval, yval,
                    nr, lambda0, zero_tem00_gouy
                )

    return out.base
