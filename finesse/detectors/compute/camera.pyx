#cython: boundscheck=False, wraparound=False, initializedcheck=False

r"""
Functions for computing images of a beam at arbitrary points
in the interferometer configuration.

.. _camera_equations:

Camera Equations
----------------

Each function in this sub-module has two modes - single frequency (mimicking
amplitude detectors at each coordinate) and multi frequency (mimicking CCD
cameras).

.. rubric:: Single-frequency mode

If the argument `f` (i.e. the field frequency to probe) is specified then this
function computes the amplitude and phase of the light field at this given
frequency, for the specified `x` and `y` coordinate. The light field at frequency
:math:`\omega_{\mathrm{i}}` is given by a complex number (:math:`z`) and is calculated
as follows:

.. math::
    z(x, y) = \displaystyle\sum_{\mathrm{j}} \sum_{nm} u_{nm}(x, y) a_{\mathrm{j}nm}
    \quad\text{with}\quad
    \left\{\,\mathrm{j}\,|\,\mathrm{j} \in [0, \dots, N] \wedge \omega_{\mathrm{j}} = \omega_{\mathrm{i}}\right\}.

.. rubric:: Multi-frequency mode

Otherwise, if `f` is not specified, then this function acts like a CCD camera for the
given pixel. It plots the *beam intensity* as a function of the `x` and `y` coordinates
given. The output is a real number computed as:

.. math::
    s(x, y) = \displaystyle\sum_{\mathrm{ij}} \sum_{nm} u_{nm}(x, y) u_{nm}^*(x,y) a_{\mathrm{i}nm} a_{\mathrm{j}nm}^*
    \quad\text{with}\quad
    \left\{\,\mathrm{i,j}\,|\,\mathrm{i,j} \in [0, \dots, N] \wedge \omega_{\mathrm{i}} = \omega_{\mathrm{j}}\right\}.
"""

from cython.parallel import prange

cimport numpy as np
import numpy as np

from finesse.cmath.cmath cimport conj, csqrt, cimag
from finesse.cmath.cmath cimport sqrt
from finesse.cmath cimport complex_t
from finesse.cmath cimport Math
from finesse.cmath cimport ComplexMath
from finesse.cmath cimport Gaussian
from finesse.cmath cimport HOM
from finesse.cmath cimport UnmPrecomputedData

from finesse.simulations.base cimport BaseSimulation

cdef extern from "../../constants.h":
    long double PI
    double INV_ROOT2
    double complex COMPLEX_0


cdef UnmPrecomputedData pre_compute_geometries(
    complex_t qx, complex_t qy,
    double nr, double lambda0
) nogil:
    cdef UnmPrecomputedData upd
    upd.k = 2.0 * PI / lambda0 * nr
    upd.w0x = Gaussian.w0_size(qx, nr, lambda0)
    upd.w0y = Gaussian.w0_size(qy, nr, lambda0)
    upd.root2_on_wx = sqrt(2) / Gaussian.w_size(qx, nr, lambda0)
    upd.root2_on_wy = sqrt(2) / Gaussian.w_size(qy, nr, lambda0)
    upd.inv_qx = ComplexMath.inverse_unsafe(qx)
    upd.inv_qy = ComplexMath.inverse_unsafe(qy)
    upd.z1x = csqrt((0.0 + cimag(qx) * 1j) / qx)
    upd.z1y = csqrt((0.0 + cimag(qy) * 1j) / qy)
    upd.z2x = csqrt((0.0 + cimag(qx) * 1j) * conj(qx) / ((0.0 - cimag(qx) * 1j) * qx))
    upd.z2y = csqrt((0.0 + cimag(qy) * 1j) * conj(qy) / ((0.0 - cimag(qy) * 1j) * qy))

    return upd


cdef complex_t monochromatic_beam_pixel(
    BaseSimulation DC, Py_ssize_t node_id,
    const double [::1] freqs, const int[:, ::1] homs,
    complex_t qx, complex_t qy,
    double x, double y,
    double f,
    UnmPrecomputedData* upd,
    bint zero_tem00_gouy,
    const int[:, ::1] mask,
) nogil:
    cdef:
        int n, m
        Py_ssize_t freq_idx, field_idx
        double freq
        complex_t at
        complex_t z_ij = COMPLEX_0
        double phase
        Py_ssize_t Nfreqs = freqs.shape[0]
        Py_ssize_t Nfields = homs.shape[0]

    for freq_idx in range(Nfreqs):
        freq = freqs[freq_idx]
        if Math.float_eq(freq, f):
            at = COMPLEX_0
            for field_idx in range(Nfields):
                n = homs[field_idx][0]
                m = homs[field_idx][1]

                if HOM.in_mask(n, m, mask):
                    continue

                if zero_tem00_gouy:
                    phase = n * Gaussian.gouy(qx) + m * Gaussian.gouy(qy)
                else:
                    phase = (n + 0.5) * Gaussian.gouy(qx) + (m + 0.5) * Gaussian.gouy(qy)

                at += (
                    HOM.u_nm(n, m, x, y, upd)
                    * ComplexMath.rotate(
                        DC.get_DC_out_fast(node_id, freq_idx, field_idx), -phase
                    )
                    * INV_ROOT2
                )

            z_ij += at

    return z_ij


cdef complex_t spectral_beam_pixel(
    BaseSimulation DC, Py_ssize_t node_id,
    const double [::1] freqs, const int[:, ::1] homs,
    complex_t qx, complex_t qy,
    double x, double y,
    UnmPrecomputedData* upd,
    bint zero_tem00_gouy,
    const int[:, ::1] mask,
) nogil:
    cdef:
        int n, m
        Py_ssize_t freq_idx_outer, freq_idx_inner, field_idx
        complex_t z_ij = COMPLEX_0
        complex_t unm, at1, at2
        double phase
        Py_ssize_t Nfreqs = freqs.shape[0]
        Py_ssize_t Nfields = homs.shape[0]

    for freq_idx_outer in range(Nfreqs):
        for freq_idx_inner in range(Nfreqs):
            if not Math.float_eq(freqs[freq_idx_outer], freqs[freq_idx_inner]):
                continue

            at1 = at2 = COMPLEX_0

            for field_idx in range(Nfields):
                n = homs[field_idx][0]
                m = homs[field_idx][1]

                if HOM.in_mask(n, m, mask):
                    continue

                if zero_tem00_gouy:
                    phase = n * Gaussian.gouy(qx) + m * Gaussian.gouy(qy)
                else:
                    phase = (n + 0.5) * Gaussian.gouy(qx) + (m + 0.5) * Gaussian.gouy(qy)

                unm = HOM.u_nm(n, m, x, y, upd)
                at1 += (
                    unm
                    * ComplexMath.rotate(
                        DC.get_DC_out_fast(node_id, freq_idx_outer, field_idx), -phase
                    )
                    * INV_ROOT2
                )
                at2 += (
                    unm
                    * ComplexMath.rotate(
                        DC.get_DC_out_fast(node_id, freq_idx_inner, field_idx), -phase
                    )
                    * INV_ROOT2
                )

            z_ij += at1 * conj(at2)

    return z_ij


def pixel_output(
    BaseSimulation DC, Py_ssize_t node_id,
    const double[::1] freqs, const int[:, ::1] homs,
    complex_t qx, complex_t qy,
    double x, double y,
    double nr, double lambda0,
    bint zero_tem00_gouy,
    const int[:, ::1] mask,
    f=None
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

    freqs : contiguous array
        Array of frequency values in the simulation.

    homs : contiguous array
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

    mask : contiguous array
        Array of HG modes to "mask-out" (i.e zero their contributions).

    f : double, optional
        Probing frequency. Defaults to `None` such that the image pixel
        is computed over all frequencies.
    """
    cdef:
        double given_freq
        UnmPrecomputedData upd

    upd = pre_compute_geometries(qx, qy, nr, lambda0)

    if f is not None:
        given_freq = <double>f
        return monochromatic_beam_pixel(
            DC, node_id, freqs, homs, qx, qy, x, y, given_freq,
            &upd, zero_tem00_gouy, mask
        )

    else:
        return spectral_beam_pixel(
            DC, node_id, freqs, homs, qx, qy, x, y,
            &upd, zero_tem00_gouy, mask
        )


def line_output(
    BaseSimulation DC, Py_ssize_t node_id,
    const double[::1] freqs, const int[:, ::1] homs,
    complex_t qx, complex_t qy,
    double nr, double lambda0,
    double[::1] line, double const_coord,
    unicode direction,
    bint zero_tem00_gouy,
    const int[:, ::1] mask,
    f=None,
    complex_t[::1] out=None
):
    """
    Computes a scan line of pixels, at the specified `x` and `y` positions, of the image
    of a beam.

    Parameters
    ----------
    DC : BaseSimulation
        The simulation handle.

    node_id : int
        Index / ID of the node to compute the image at.

    freqs : contiguous array
        Array of frequency values in the simulation.

    homs : contiguous array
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

    line : contiguous array
        Position of pixels in changing dimension.

    const_coord : double
        Position of pixel in constant dimension.

    direction : str
        Axis direction to scan over.

    zero_tem00_gouy : bool
        Flag indicating whether to to zero the phase of TEM00.

    mask : contiguous array
        Array of HG modes to "mask-out" (i.e zero their contributions).

    f : double, optional
        Probing frequency. Defaults to `None` such that the image pixel
        is computed over all frequencies.

    out : contiguous array, optional
        Array in which the scan line data are stored. If not specified
        then a new :class:`numpy.ndarray` object is returned.

    Returns
    -------
    scan_line : :class:`numpy.ndarray`
        The array of scan line data as a numpy array. If `out`
        is specified then this array object is returned.
    """
    cdef:
        Py_ssize_t i
        double given_freq
        double xval, yval
        Py_ssize_t Npts = line.shape[0]
        bint scan_x = direction == 'x'

        np.ndarray[complex_t, ndim=1] scan_line

        UnmPrecomputedData upd

    if out is None:
        scan_line = np.zeros(Npts, dtype=np.complex128)
        out = scan_line

    upd = pre_compute_geometries(qx, qy, nr, lambda0)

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
                &upd, zero_tem00_gouy, mask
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
                &upd, zero_tem00_gouy, mask
            )

    return out.base


def ccd_output(
    BaseSimulation DC, Py_ssize_t node_id,
    const double[::1] freqs, const int[:, ::1] homs,
    complex_t qx, complex_t qy,
    double nr, double lambda0,
    double[::1] x, double[::1] y,
    bint zero_tem00_gouy,
    const int[:, ::1] mask,
    f=None,
    complex_t[:, ::1] out=None
):
    """
    Computes the full image of a beam.


    Parameters
    ----------
    DC : BaseSimulation
        The simulation handle.

    node_id : int
        Index / ID of the node to compute the image at.

    freqs : contiguous array
        Array of frequency values in the simulation.

    homs : contiguous array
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

    x : contiguous array
        Array of :math:`x` coordinates for image data.

    y : contiguous array
        Array of :math:`y` coordinates for image data.

    zero_tem00_gouy : bool
        Flag indicating whether to to zero the phase of TEM00.

    mask : contiguous array
        Array of HG modes to "mask-out" (i.e zero their contributions).

    f : double, optional
        Probing frequency. Defaults to `None` such that the image pixel
        is computed over all frequencies.

    out : contiguous array, optional
        Array in which the image data are stored. If not specified
        then a new :class:`numpy.ndarray` object is returned.

    Returns
    -------
    scan_line : :class:`numpy.ndarray`
        The array of image data as a numpy array. If `out`
        is specified then this array object is returned.
    """
    cdef:
        Py_ssize_t i, j
        double given_freq
        double xval, yval
        Py_ssize_t Npts = x.shape[0]

        np.ndarray[complex_t, ndim=2] image

        UnmPrecomputedData upd

    if out is None:
        image = np.zeros((Npts, Npts), dtype=np.complex128)
        out = image

    upd = pre_compute_geometries(qx, qy, nr, lambda0)

    if f is not None:
        given_freq = <double>f
        for i in prange(Npts, nogil=True):
            xval = x[i]

            for j in range(Npts):
                yval = y[j]

                out[i][j] = monochromatic_beam_pixel(
                    DC, node_id, freqs, homs, qx, qy, xval, yval, given_freq,
                    &upd, zero_tem00_gouy, mask
                )
    else:
        for i in prange(Npts, nogil=True):
            xval = x[i]

            for j in range(Npts):
                yval = y[j]

                out[i][j] = spectral_beam_pixel(
                    DC, node_id, freqs, homs, qx, qy, xval, yval,
                    &upd, zero_tem00_gouy, mask
                )

    return out.base
