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

import logging

from cython.parallel import prange
cimport numpy as np
import numpy as np

from finesse.cmath.cmath cimport conj, csqrt, creal, cimag
from finesse.cmath.cmath cimport sqrt, cos, sin
from finesse.cmath cimport complex_t
from finesse.cmath cimport Math
from finesse.cmath cimport ComplexMath
from finesse.cmath cimport Gaussian
from finesse.cmath cimport HOM
from finesse.cmath cimport UnmPrecomputedData

from finesse.components.matrixfill cimport (
    DetectorWorkspace,
    OutputFuncWrapper,
)

from finesse.simulations.base cimport BaseSimulation, NodeBeamParam

cdef extern from "../../constants.h":
    double INV_ROOT2
    double complex COMPLEX_0


LOGGER = logging.getLogger(__name__)


cdef class CameraWorkspace(DetectorWorkspace):
    """Workspace class for cameras."""

    def __init__(self, owner, sims, x, y):
        super().__init__(owner, sims)

        cdef int unm_cache_size

        self.DC = sims[0]
        self.node_id = self.DC.node_id(owner._node)
        self.mask = owner.mask
        self.nr = owner._nr

        # TODO (sjr) Frequencies probably cached in some way in !17 so replace this when merged
        self.frequencies = np.array(
            [float(freq.f) for freq in self.DC.frequencies if not freq.is_audio]
        )

        if isinstance(x, np.ndarray):
            self.x_view = x
            scan_ax = XAXIS
        else:
            self.x_view = np.array([x])

        if isinstance(y, np.ndarray):
            self.y_view = y
            scan_ax = YAXIS
        else:
            self.y_view = np.array([y])

        self.xpts = self.x_view.shape[0]
        self.ypts = self.y_view.shape[0]

        unm_cache_size = self.xpts * self.ypts * self.DC.model_data.num_HOMs
        # limit the size of unm_cache -> if beyond this limit
        # then unm data is computed at each point instead
        if unm_cache_size < 10e6:
            self.unm_cache = np.zeros(
                (self.xpts, self.ypts, self.DC.model_data.num_HOMs),
                dtype=np.complex128,
            )
        else:
            LOGGER.warning(
                "Npixels * Nhoms = %d is larger than allowed limit, "
                "switching off caching of unm data for this camera.",
                unm_cache_size
            )
            self.unm_cache = None

        self.phase_cache = np.zeros((self.DC.model_data.num_HOMs, 2))

    cpdef pre_compute_geometries(self, complex_t qx, complex_t qy):
        """Pre compute variables commonly used by the u_nm distribution function.

        Parameters
        ----------
        qx : complex
            Beam parameter in tangential plane.

        qy : complex
            Beam parameter in sagittal plane.
        """
        self.upd = HOM.pre_compute_geometries(
            qx, qy, self.nr, self.DC.model_data.lambda0
        )

    cpdef cache(self):
        """Cache, or re-cache, the u_nm distribution and Gouy phase data."""
        cdef:
            Py_ssize_t i, j, k
            int n, m
            double xval, yval

            double n0 = 0.0
            double m0 = 0.0
            double phase

        if not self.DC.model_data.zero_tem00_gouy:
            n0 = 0.5
            m0 = 0.5

        if self.unm_cache is not None:
            for i in prange(self.xpts, nogil=True):
                xval = self.x_view[i]
                for j in range(self.ypts):
                    yval = self.y_view[j]

                    for k in range(self.DC.model_data.num_HOMs):
                        n = self.DC.homs_view[k][0]
                        m = self.DC.homs_view[k][1]

                        self.unm_cache[i][j][k] = HOM.u_nm(n, m, xval, yval, &self.upd)

        for i in range(self.DC.model_data.num_HOMs):
            n = self.DC.homs_view[i][0]
            m = self.DC.homs_view[i][1]

            phase = (n + n0) * self.upd.gouyx + (m + m0) * self.upd.gouyy

            self.phase_cache[i][0] = cos(phase)
            self.phase_cache[i][1] = -sin(phase)


cdef class CCDWorkspace(CameraWorkspace):
    def __init__(self, owner, sims, x, y, out):
        super().__init__(owner, sims, x, y)

        self.out = out


cdef class CCDLineWorkspace(CameraWorkspace):
    def __init__(self, owner, sims, x, y, out):
        super().__init__(owner, sims, x, y)

        self.out = out


cdef class FieldCameraWorkspace(CameraWorkspace):
    def __init__(self, owner, sims, x, y, double f, out):
        super().__init__(owner, sims, x, y)

        self.out = out
        self.f = f


cdef class FieldLineWorkspace(CameraWorkspace):
    def __init__(self, owner, sims, x, y, double f, out):
        super().__init__(owner, sims, x, y)

        self.out = out
        self.f = f


cdef class FieldPixelWorkspace(CameraWorkspace):
    def __init__(self, owner, sims, x, y, double f):
        super().__init__(owner, sims, x, y)

        self.f = f


cdef complex_t field_beam_pixel(
    CameraWorkspace cws,
    Py_ssize_t i,
    Py_ssize_t j,
    double f,
) nogil:
    cdef:
        Py_ssize_t freq_idx, field_idx
        int n, m
        complex_t z_ij = COMPLEX_0
        complex_t unm, at
        double cph, sph, freq

        Py_ssize_t node_id = cws.node_id

        Py_ssize_t Nfreqs = cws.frequencies.shape[0]
        Py_ssize_t Nfields = cws.DC.model_data.num_HOMs

    for freq_idx in range(Nfreqs):
        freq = cws.frequencies[freq_idx]
        if Math.float_eq(freq, f):
            at = COMPLEX_0
            for field_idx in range(Nfields):
                n = cws.DC.homs_view[field_idx][0]
                m = cws.DC.homs_view[field_idx][1]

                if HOM.in_mask(n, m, cws.mask):
                    continue

                cph = cws.phase_cache[field_idx][0]
                sph = cws.phase_cache[field_idx][1]
                unm = get_unm(cws, n, m, i, j, field_idx)
                at += (
                    unm
                    * ComplexMath.rotate2(
                        cws.DC.get_DC_out_fast(node_id, freq_idx, field_idx),
                        cph,
                        sph
                    )
                    * INV_ROOT2
                )

            z_ij += at

    return z_ij


cdef double ccd_beam_pixel(CameraWorkspace cws, Py_ssize_t i, Py_ssize_t j) nogil:
    cdef:
        Py_ssize_t freq_idx_outer, freq_idx_inner, field_idx
        int n, m
        complex_t z_ij = COMPLEX_0
        complex_t unm, at1, at2
        double cph, sph

        Py_ssize_t node_id = cws.node_id

        Py_ssize_t Nfreqs = cws.frequencies.shape[0]
        Py_ssize_t Nfields = cws.DC.model_data.num_HOMs

    for freq_idx_outer in range(Nfreqs):
        for freq_idx_inner in range(Nfreqs):
            if not Math.float_eq(
                cws.frequencies[freq_idx_outer],
                cws.frequencies[freq_idx_inner]
            ):
                continue

            at1 = at2 = COMPLEX_0

            for field_idx in range(Nfields):
                n = cws.DC.homs_view[field_idx][0]
                m = cws.DC.homs_view[field_idx][1]

                if HOM.in_mask(n, m, cws.mask):
                    continue

                cph = cws.phase_cache[field_idx][0]
                sph = cws.phase_cache[field_idx][1]
                unm = get_unm(cws, n, m, i, j, field_idx)
                at1 += (
                    unm
                    * ComplexMath.rotate2(
                        cws.DC.get_DC_out_fast(node_id, freq_idx_outer, field_idx),
                        cph,
                        sph
                    )
                    * INV_ROOT2
                )
                at2 += (
                    unm
                    * ComplexMath.rotate2(
                        cws.DC.get_DC_out_fast(node_id, freq_idx_inner, field_idx),
                        cph,
                        sph
                    )
                    * INV_ROOT2
                )

            z_ij += at1 * conj(at2)

    return creal(z_ij)


cdef complex_t get_unm(
    CameraWorkspace cws,
    int n,
    int m,
    Py_ssize_t i,
    Py_ssize_t j,
    Py_ssize_t k
) nogil:
    if cws.unm_cache is not None:
        return cws.unm_cache[i][j][k]

    return HOM.u_nm(n, m, cws.x_view[i], cws.y_view[j], &cws.upd)


# TODO (sjr) Move this logic into BaseSimulation so that
#            initial caches can be computed there (see camera.pxd comments)
#            (rather than in _get_workspace methods
#            of each Camera) and to avoid re-calling this
#            function unnecessarily
cdef void check_changing_q(CameraWorkspace ws):
    cdef:
        NodeBeamParam q = ws.DC.trace[ws.node_id]

    if q.is_changing:
        ws.pre_compute_geometries(q.qx, q.qy)
        ws.cache()


field_pixel_output = OutputFuncWrapper.make_from_ptr(c_field_pixel_output)
cdef c_field_pixel_output(DetectorWorkspace dws):
    cdef:
        FieldPixelWorkspace ws = <CameraWorkspace> dws

    check_changing_q(ws)

    return field_beam_pixel(ws, 0, 0, ws.f)


ccd_pixel_output = OutputFuncWrapper.make_from_ptr(c_ccd_pixel_output)
cdef c_ccd_pixel_output(DetectorWorkspace dws):
    cdef:
        CameraWorkspace ws = <CameraWorkspace> dws

    check_changing_q(ws)

    return ccd_beam_pixel(ws, 0, 0)


field_line_output = OutputFuncWrapper.make_from_ptr(c_field_line_output)
cdef c_field_line_output(DetectorWorkspace dws):
    cdef:
        FieldLineWorkspace ws = <CameraWorkspace> dws
        Py_ssize_t i, Npts

    check_changing_q(ws)

    if ws.scan_ax == XAXIS:
        Npts = ws.xpts
    else:
        Npts = ws.ypts

    if ws.scan_ax == XAXIS:
        for i in prange(Npts, nogil=True):
            ws.out[i] = field_beam_pixel(ws, i, 0, ws.f)
    else:
        for i in prange(Npts, nogil=True):
            ws.out[i] = field_beam_pixel(ws, 0, i, ws.f)

    return ws.out.base.copy()

ccd_line_output = OutputFuncWrapper.make_from_ptr(c_ccd_line_output)
cdef c_ccd_line_output(DetectorWorkspace dws):
    cdef:
        CCDLineWorkspace ws = <CameraWorkspace> dws
        Py_ssize_t i, Npts

    check_changing_q(ws)

    if ws.scan_ax == XAXIS:
        Npts = ws.xpts
    else:
        Npts = ws.ypts

    if ws.scan_ax == XAXIS:
        for i in prange(Npts, nogil=True):
            ws.out[i] = ccd_beam_pixel(ws, i, 0)
    else:
        for i in prange(Npts, nogil=True):
            ws.out[i] = ccd_beam_pixel(ws, 0, i)

    return ws.out.base.copy()

field_camera_output = OutputFuncWrapper.make_from_ptr(c_field_camera_output)
cdef c_field_camera_output(DetectorWorkspace dws):
    cdef:
        FieldCameraWorkspace ws = <CameraWorkspace> dws
        Py_ssize_t i, j

    check_changing_q(ws)

    for i in prange(ws.xpts, nogil=True):
        for j in range(ws.ypts):
            ws.out[i][j] = field_beam_pixel(ws, i, j, ws.f)

    return ws.out.base.copy()

ccd_output = OutputFuncWrapper.make_from_ptr(c_ccd_output)
cdef c_ccd_output(DetectorWorkspace dws):
    cdef:
        CCDWorkspace ws = <CameraWorkspace> dws
        Py_ssize_t i, j

    check_changing_q(ws)

    for i in prange(ws.xpts, nogil=True):
        for j in range(ws.ypts):
            ws.out[i][j] = ccd_beam_pixel(ws, i, j)

    return ws.out.base.copy()
