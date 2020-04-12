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

from finesse.cmath.cmath cimport conj, csqrt, creal, cimag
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


cdef complex_t field_beam_pixel(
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


cdef double ccd_beam_pixel(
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

    return creal(z_ij)


def field_pixel_output(
    BaseSimulation DC,
    Py_ssize_t node_id,
    double x,
    double y,
    double f,
    const double[::1] freqs,
    const int[:, ::1] homs,
    complex_t qx,
    complex_t qy,
    double nr,
    double lambda0,
    bint zero_tem00_gouy,
    const int[:, ::1] mask,
):
    cdef UnmPrecomputedData upd = pre_compute_geometries(qx, qy, nr, lambda0)

    return field_beam_pixel(
        DC,
        node_id,
        freqs,
        homs,
        qx,
        qy,
        x,
        y,
        f,
        &upd,
        zero_tem00_gouy,
        mask,
    )


def ccd_pixel_output(
    BaseSimulation DC,
    Py_ssize_t node_id,
    double x,
    double y,
    const double[::1] freqs,
    const int[:, ::1] homs,
    complex_t qx,
    complex_t qy,
    double nr,
    double lambda0,
    bint zero_tem00_gouy,
    const int[:, ::1] mask,
):
    cdef UnmPrecomputedData upd = pre_compute_geometries(qx, qy, nr, lambda0)

    return ccd_beam_pixel(
        DC,
        node_id,
        freqs,
        homs,
        qx,
        qy,
        x,
        y,
        &upd,
        zero_tem00_gouy,
        mask,
    )


def field_line_output(
    BaseSimulation DC,
    Py_ssize_t node_id,
    const double[::1] line,
    double const_coord,
    unicode direction,
    double f,
    const double[::1] freqs,
    const int[:, ::1] homs,
    complex_t qx,
    complex_t qy,
    double nr,
    double lambda0,
    bint zero_tem00_gouy,
    const int[:, ::1] mask,
    complex_t[::1] out=None,
):
    cdef:
        Py_ssize_t i
        double xval, yval
        Py_ssize_t Npts = line.shape[0]
        bint scan_x = direction == 'x'

        np.ndarray[complex_t, ndim=1] scan_line

        UnmPrecomputedData upd = pre_compute_geometries(qx, qy, nr, lambda0)

    if out is None:
        scan_line = np.zeros(Npts, dtype=np.complex128)
        out = scan_line

    for i in prange(Npts, nogil=True):
        if scan_x:
            xval = line[i]
            yval = const_coord
        else:
            xval = const_coord
            yval = line[i]

        out[i] = field_beam_pixel(
            DC, node_id, freqs, homs, qx, qy, xval, yval, f,
            &upd, zero_tem00_gouy, mask
        )

    return out.base


def ccd_line_output(
    BaseSimulation DC,
    Py_ssize_t node_id,
    const double[::1] line,
    double const_coord,
    unicode direction,
    const double[::1] freqs,
    const int[:, ::1] homs,
    complex_t qx,
    complex_t qy,
    double nr,
    double lambda0,
    bint zero_tem00_gouy,
    const int[:, ::1] mask,
    double[::1] out=None,
):
    cdef:
        Py_ssize_t i
        double xval, yval
        Py_ssize_t Npts = line.shape[0]
        bint scan_x = direction == 'x'

        np.ndarray[double, ndim=1] scan_line

        UnmPrecomputedData upd = pre_compute_geometries(qx, qy, nr, lambda0)

    if out is None:
        scan_line = np.zeros(Npts, dtype=np.float64)
        out = scan_line

    for i in prange(Npts, nogil=True):
        if scan_x:
            xval = line[i]
            yval = const_coord
        else:
            xval = const_coord
            yval = line[i]

        out[i] = ccd_beam_pixel(
            DC, node_id, freqs, homs, qx, qy, xval, yval,
            &upd, zero_tem00_gouy, mask
        )

    return out.base


def field_camera_output(
    BaseSimulation DC,
    Py_ssize_t node_id,
    const double[::1] x,
    const double[::1] y,
    double f,
    const double[::1] freqs,
    const int[:, ::1] homs,
    complex_t qx,
    complex_t qy,
    double nr,
    double lambda0,
    bint zero_tem00_gouy,
    const int[:, ::1] mask,
    complex_t[:, ::1] out=None
):
    cdef:
        Py_ssize_t i, j
        double xval, yval
        Py_ssize_t Npts = x.shape[0]

        np.ndarray[complex_t, ndim=2] image

        UnmPrecomputedData upd = pre_compute_geometries(qx, qy, nr, lambda0)

    if out is None:
        image = np.zeros((Npts, Npts), dtype=np.complex128)
        out = image

    for i in prange(Npts, nogil=True):
        xval = x[i]

        for j in range(Npts):
            yval = y[j]

            out[i][j] = field_beam_pixel(
                DC, node_id, freqs, homs, qx, qy, xval, yval, f,
                &upd, zero_tem00_gouy, mask
            )

    return out.base


def ccd_output(
    BaseSimulation DC,
    Py_ssize_t node_id,
    const double[::1] x,
    const double[::1] y,
    const double[::1] freqs,
    const int[:, ::1] homs,
    complex_t qx,
    complex_t qy,
    double nr,
    double lambda0,
    bint zero_tem00_gouy,
    const int[:, ::1] mask,
    double[:, ::1] out=None
):
    cdef:
        Py_ssize_t i, j
        double xval, yval
        Py_ssize_t Npts = x.shape[0]

        np.ndarray[double, ndim=2] image

        UnmPrecomputedData upd = pre_compute_geometries(qx, qy, nr, lambda0)

    if out is None:
        image = np.zeros((Npts, Npts), dtype=np.float64)
        out = image

    for i in prange(Npts, nogil=True):
        xval = x[i]

        for j in range(Npts):
            yval = y[j]

            out[i][j] = ccd_beam_pixel(
                DC, node_id, freqs, homs, qx, qy, xval, yval,
                &upd, zero_tem00_gouy, mask
            )

    return out.base
