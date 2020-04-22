"""Detectors for capturing images, slices and single pixels of
a beam.

The camera types are split into two categories (CCDs and ComplexCameras)
based on the mathematical implementation shown in :ref:`camera_equations`.
"""

from abc import ABC, abstractmethod
import numbers

import numpy as np
import logging

from finesse.element import model_parameter, Rebuild

from finesse.detectors.general import Detector
from finesse.detectors.compute import (
    field_pixel_output,
    ccd_pixel_output,
    field_line_output,
    ccd_line_output,
    field_camera_output,
    ccd_output,
)
from finesse.utilities.misc import find_nearest


LOGGER = logging.getLogger(__name__)


class Camera(Detector, ABC):
    """Base camera class.

    Parameters
    ----------
    name : str
        Unique name of the camera.

    node : :class:`.OpticalNode`
        Node at which to detect.

    w0_scaled : bool
        Flag indicating whether the :math:`x`, :math:`y` axes
        should be scaled to the waist-size of the beam parameter
        at `node`.

    dtype : :class:`numpy.dtype` or str
        The data-type of the pixels.

    shape : tuple
        Dimensions of the camera image.
    """

    def __init__(self, name, node, w0_scaled, dtype, shape, **kwargs):
        Detector.__init__(self, name, node, dtype=dtype, shape=shape, **kwargs)
        self.__waist_scaled = w0_scaled in (True, 1, "True", "true", "Y", "y")
        self._nr = self._node.space.nr if self._node.space is not None else 1.0
        self._captured_first = False

        self._changing_check = set()

    @abstractmethod
    def get_output(self, DC, AC):
        pass

    @property
    def is_waist_scaled(self):
        """Flag for whether the x and y co-ordinates have been scaled by the waist-size
        of the beam parameter at the detection node.

        :getter: Returns `True` if x and y have been scaled by the beam waist, `False` otherwise.
        """
        return self.__waist_scaled

    def _needs_recompute(self, sim, changing, freqs_changing):
        # FIXME (sjr) Need a flag checking whether matrix has been re-solved
        #             as camera output will change if fields have changed
        return (
            changing
            or freqs_changing
            or self._model._trace_changed
            or not self._captured_first
            or True  # FIXME (sjr) see above - always re-computing for now until above implemented
        )

    # returns simulation, is_caching, frequency
    def _caching(self, is_changing, DC, AC, f=None):
        changing = len(is_changing) and is_changing.issubset(self._changing_check)

        if f is None:
            freq = None
            sim = DC
        else:
            freq = DC.frequency_map.get(f, None)
            sim = DC

            if freq is None and AC is not None:
                freq = AC.frequency_map.get(f, None)
                sim = AC

            if freq is None:
                sim = None
                LOGGER.warning(
                    "Camera %s is looking for a frequency: %f Hz"
                    " that is not being modelled, returning None",
                    self.name,
                    f,
                )
                return None, True, None

        freqs_changing = any(freq_.symbol.is_changing for freq_ in sim.frequencies)

        if not self._needs_recompute(sim, changing, freqs_changing):
            LOGGER.info(
                "Returning cached image in %s as no dependencies changed.", self.name,
            )
            return sim, True, freq

        if freqs_changing or not self._captured_first:
            self._cached_freqs = np.array(
                [float(freq_.f) for freq_ in sim.frequencies if not freq_.is_audio]
            )
            self._captured_first = True

        return sim, False, freq


class Image:
    r"""Data structure representation of an image.

    Parameters
    ----------
    xlim : sequence or scalar
        Limits of the x-dimension of the image. If a single number is given then
        this will be computed as :math:`x_{\mathrm{lim}} = [-|x|, +|x|]`.

    ylim : sequence or scalar
        Limits of the y-dimension of the image. If a single number is given then
        this will be computed as :math:`y_{\mathrm{lim}} = [-|y|, +|y|]`.

    npts : int
        Number of points for both the x and y axes.

    dtype : str or dtype
        Data type of the image to pass to NumPy for array creation.
    """

    def __init__(self, xlim, ylim, npts, dtype):
        xl, xu = _check_limits(xlim)
        yl, yu = _check_limits(ylim)

        self._x = np.linspace(xl, xu, npts)
        self._y = np.linspace(yl, yu, npts)

        self._out = np.zeros((npts, npts), dtype=dtype)

    @property
    def x(self):
        """The array of data points for the x-axis.

        :getter: Returns the :class:`numpy.ndarray` containing the x-axis points.
        """
        return self._x

    @property
    def y(self):
        """The array of data points for the y-axis.

        :getter: Returns the :class:`numpy.ndarray` containing the y-axis points.
        """
        return self._y

    def at(self, x=None, y=None):
        """Retrieves a slice or single pixel of the output image.

        Parameters
        ----------
        x : scalar, optional
            Value indicating where to take a y-slice of the image or,
            if used in conjunction with `y`, which pixel to return. Defaults
            to `None`.

        y : scalar, optional
            Value indicating where to take a x-slice of the image or,
            if used in conjunction with `x`, which pixel to return. Defaults
            to `None`.

        magnitude : bool, optional
            Returns the amplitude of the detected field if `True`. Otherwise
            returns the full complex description.

        Returns
        -------
        out : :class:`numpy.ndarray` or float
            Either a slice of the image or a single pixel at the specified co-ordinates.
        """
        if x is None and y is None:
            return self._out.copy()

        if x is None:
            nearest_idx = find_nearest(self._y, y, index=True)
            values = self._out[nearest_idx][:]
            return values.copy()

        if y is None:
            nearest_idx = find_nearest(self._x, x, index=True)
            values = self._out[:, nearest_idx]
            return values.copy()

        nearest_indices = (
            find_nearest(self._x, x, index=True),
            find_nearest(self._y, y, index=True),
        )
        values = self._out[nearest_indices]
        return values.copy()


class ScanLine:
    r"""Data structure representation of a slice of an image.

    Parameters
    ----------
    x : scalar or array-like
        The x co-ordinate(s) of the scan-line to measure. If this is the scanning axis then it
        should be specified as a limit of this axis, i.e. a single number gives
        :math:`x_{\mathrm{axis}} \in [-x, +x]`, or a tuple of size two gives
        :math:`x_{\mathrm{axis}} \in [x[0], x[1]]`.

    y : scalar or array-like
        The y co-ordinate(s) of the scan-line to measure. If this is the scanning axis then it
        should be specified as a limit of this axis, i.e. a single number gives
        :math:`y_{\mathrm{axis}} \in [-y, +y]`, or a tuple of size two gives
        :math:`y_{\mathrm{axis}} \in [y[0], y[1]]`.

    npts : int
        Number of points in slice axis.

    direction : str
        Slice axis - i.e. 'x' for x-axis, 'y' for y-axis.

    dtype : str or dtype
        Data type of the slice to pass to NumPy for array creation.
    """

    def __init__(self, x, y, npts, direction, dtype):
        self.__direction = direction

        if self.__direction == "x":
            xl, xu = _check_limits(x)
            self._x = np.linspace(xl, xu, npts)

            if y is None:
                self._y = 0
            else:
                self._y = y
        else:
            yl, yu = _check_limits(y)
            self._y = np.linspace(yl, yu, npts)

            if x is None:
                self._x = 0
            else:
                self._x = x

        self._out = np.zeros(npts, dtype=dtype)

    @property
    def direction(self):
        """The slice axis - i.e. 'x' for x-axis, 'y' for y-axis.

        :getter: Returns a string determining the slice axis (read-only).
        """
        return self.__direction

    @property
    def x(self):
        """The x co-ordinate or slice.

        If :attr:`ScanLine.direction` is 'x' then this will be an array
        containing the x-slice data points, otherwise it will be a single
        value.

        :getter: Returns the x co-ordinate or slice.
        """
        return self._x

    @property
    def y(self):
        """The y co-ordinate or slice.

        If :attr:`ScanLine.direction` is 'y' then this will be an array
        containing the y-slice data points, otherwise it will be a single
        value.

        :getter: Returns the y co-ordinate or slice.
        """
        return self._y


class Pixel:
    r"""Data structure representation of a pixel of an image.

    Parameters
    ----------
    x : scalar
        The x co-ordinate of the pixel.

    y : scalar
        The y co-ordinate of the pixel.

    dtype : str or dtype
        Data type of the pixel.
    """

    def __init__(self, x, y, dtype):
        self.x = x
        self.y = y

        if dtype == np.complex128:
            self._out = complex(0, 0)
        else:
            self._out = 0.0


class CCDCamera(Camera, ABC):
    """Abstract type for cameras which detect pixel intensity.

    Parameters
    ----------
    name : str
        Unique name of the camera.

    node : :class:`.OpticalNode`
        Node at which to detect.

    w0_scaled : bool, optional; default: True
        Flag indicating whether the :math:`x`, :math:`y` axes
        should be scaled to the waist-size of the beam parameter
        at `node`.
    """

    def __init__(self, name, node, w0_scaled=True, **kwargs):
        if isinstance(self, Image):
            shape = self._x.shape[0], self._y.shape[0]
        elif isinstance(self, ScanLine):
            if self.direction == "x":
                shape = self._x.shape
            else:
                shape = self._y.shape
        elif isinstance(self, Pixel):
            shape = None
        else:
            raise TypeError(
                "Bug detected! CCDCamera does not derive from Image, "
                "ScanLine or Pixel."
            )

        Camera.__init__(self, name, node, w0_scaled, np.float64, shape, **kwargs)

    @abstractmethod
    def get_output(self, DC, AC):
        pass


class CCD(CCDCamera, Image):
    r"""Camera for detecting the full image of the beam in terms of the intensity.

    Parameters
    ----------
    name : str
        Unique name of the camera.

    node : :class:`.OpticalNode`
        Node at which to detect.

    xlim : sequence or scalar
        Limits of the x-dimension of the image. If a single number is given then
        this will be computed as :math:`x_{\mathrm{lim}} = [-|x|, +|x|]`.

    ylim : sequence or scalar
        Limits of the y-dimension of the image. If a single number is given then
        this will be computed as :math:`y_{\mathrm{lim}} = [-|y|, +|y|]`.

    npts : int
        Number of points in both axes.

    w0_scaled : bool, optional; default: True
        Flag indicating whether the :math:`x`, :math:`y` axes
        should be scaled to the waist-size of the beam parameter
        at `node`.
    """

    def __init__(self, name, node, xlim, ylim, npts, w0_scaled=True):
        Image.__init__(self, xlim, ylim, npts, dtype=np.float64)
        CCDCamera.__init__(self, name, node, w0_scaled)

    def get_output(self, DC, AC):
        values, is_changing = self._eval_parameters()
        sim, is_caching, _ = self._caching(is_changing, DC, AC)

        if sim is None:
            return None
        if is_caching:
            return self._out.copy()

        node_q_map = sim.model.last_trace
        qx, qy, _ = node_q_map[self._node]

        if self.is_waist_scaled:
            x = qx.w0 * self.x
            y = qy.w0 * self.y
        else:
            x = self.x
            y = self.y

        node_id = sim.node_id(self._node)
        ccd_output(
            DC,
            node_id,
            x,
            y,
            self._cached_freqs,
            sim.homs_view,
            qx.q,
            qy.q,
            self._nr,
            sim.model.lambda0,
            sim.model.phase_config.ZERO_TEM00_GOUY,
            self.mask,
            out=self._out,
        )

        return self._out.copy()


class CCDScanLine(CCDCamera, ScanLine):
    r"""Camera for detecting a slice of the beam in terms of the intensity.

    Parameters
    ----------
    name : str
        Unique name of the camera.

    node : :class:`.OpticalNode`
        Node at which to detect.

    npts : int
        Number of points in slice axis.

    direction : str
        Slice axis - i.e. 'x' for x-axis, 'y' for y-axis.

    x : scalar or array-like
        The x co-ordinate(s) of the scan-line to measure. If this is the scanning axis then it
        should be specified as a limit of this axis, i.e. a single number gives
        :math:`x_{\mathrm{axis}} \in [-x, +x]`, or a tuple of size two gives
        :math:`x_{\mathrm{axis}} \in [x[0], x[1]]`.

    y : scalar or array-like
        The y co-ordinate(s) of the scan-line to measure. If this is the scanning axis then it
        should be specified as a limit of this axis, i.e. a single number gives
        :math:`y_{\mathrm{axis}} \in [-y, +y]`, or a tuple of size two gives
        :math:`y_{\mathrm{axis}} \in [y[0], y[1]]`.

    w0_scaled : bool, optional; default: True
        Flag indicating whether the :math:`x`, :math:`y` axes
        should be scaled to the waist-size of the beam parameter
        at `node`.
    """

    def __init__(self, name, node, npts, direction, x=None, y=None, w0_scaled=True):
        label = "Pixel intensity"
        unit = r"W m$^{-2}$"

        ScanLine.__init__(self, x, y, npts, direction, dtype=np.float64)
        CCDCamera.__init__(self, name, node, w0_scaled, label=label, unit=unit)

    def get_output(self, DC, AC):
        values, is_changing = self._eval_parameters()
        sim, is_caching, _ = self._caching(is_changing, DC, AC)

        if sim is None:
            return None
        if is_caching:
            return self._out.copy()

        node_q_map = sim.model.last_trace
        qx, qy, _ = node_q_map[self._node]

        if self.is_waist_scaled:
            x = qx.w0 * self.x
            y = qy.w0 * self.y
        else:
            x = self.x
            y = self.y

        node_id = sim.node_id(self._node)
        ccd_line_output(
            sim,
            node_id,
            x if self.direction == "x" else y,
            y if self.direction == "x" else x,
            self.direction,
            self._cached_freqs,
            sim.homs_view,
            qx.q,
            qy.q,
            self._nr,
            sim.model.lambda0,
            sim.model.phase_config.ZERO_TEM00_GOUY,
            self.mask,
            out=self._out,
        )

        return self._out.copy()


@model_parameter("x", 0, Rebuild.HOM & Rebuild.Frequencies)
@model_parameter("y", 0, Rebuild.HOM & Rebuild.Frequencies)
class CCDPixel(CCDCamera, Pixel):
    """Camera for detecting a single pixel of the beam in terms of the intensity.

    Parameters
    ----------
    name : str
        Unique name of the camera.

    node : :class:`.OpticalNode`
        Node at which to detect.

    x : scalar, optional; default: 0
        The x co-ordinate of the pixel.

    y : scalar, optional; default: 0
        The y co-ordinate of the pixel.

    w0_scaled : bool, optional; default: True
        Flag indicating whether the :math:`x`, :math:`y` axes
        should be scaled to the waist-size of the beam parameter
        at `node`.
    """

    def __init__(self, name, node, x=0, y=0, w0_scaled=True):
        label = "Pixel intensity"
        unit = r"W m$^{-2}$"
        Pixel.__init__(self, x, y, dtype=np.float64)
        CCDCamera.__init__(self, name, node, w0_scaled, label=label, unit=unit)

        self._changing_check = set((self.x, self.y))

    def get_output(self, DC, AC):
        values, is_changing = self._eval_parameters()
        sim, is_caching, _ = self._caching(is_changing, DC, AC)

        if sim is None:
            return None
        if is_caching:
            return self._out

        node_q_map = sim.model.last_trace
        qx, qy, _ = node_q_map[self._node]

        x = values["x"]
        y = values["y"]
        if self.is_waist_scaled:
            x *= qx.w0
            y *= qy.w0

        node_id = sim.node_id(self._node)
        self._out = ccd_pixel_output(
            sim,
            node_id,
            x,
            y,
            self._cached_freqs,
            sim.homs_view,
            qx.q,
            qy.q,
            self._nr,
            sim.model.lambda0,
            sim.model.phase_config.ZERO_TEM00_GOUY,
            self.mask,
        )

        return self._out


@model_parameter("f", 0, Rebuild.Frequencies, units="Hz")
class ComplexCamera(Camera, ABC):
    """Abstract type for cameras which detect pixel amplitude and phase.

    Parameters
    ----------
    name : str
        Unique name of the camera.

    node : :class:`.OpticalNode`
        Node at which to detect.

    f : scalar, optional; default: 0
        Field frequency offset from the carrier to detect.

    w0_scaled : bool, optional; default: True
        Flag indicating whether the :math:`x`, :math:`y` axes
        should be scaled to the waist-size of the beam parameter
        at `node`.
    """

    def __init__(self, name, node, f=0, w0_scaled=True):
        if isinstance(self, Image):
            shape = self._x.shape[0], self._y.shape[0]
        elif isinstance(self, ScanLine):
            if self.direction == "x":
                shape = self._x.shape
            else:
                shape = self._y.shape
        elif isinstance(self, Pixel):
            shape = None
        else:
            raise TypeError(
                "Bug detected! ComplexCamera does not derive from Image, "
                "ScanLine or Pixel."
            )

        Camera.__init__(self, name, node, w0_scaled, dtype=np.complex128, shape=shape)

        self.f = f
        self._changing_check = set((self.f,))

    @abstractmethod
    def get_output(self, DC, AC):
        pass


@model_parameter("f", 0, Rebuild.Frequencies, units="Hz")
class FieldCamera(ComplexCamera, Image):
    r"""Camera for detecting the full image of the beam in terms of amplitude and phase.

    Parameters
    ----------
    name : str
        Unique name of the camera.

    node : :class:`.OpticalNode`
        Node at which to detect.

    xlim : sequence or scalar
        Limits of the x-dimension of the image. If a single number is given then
        this will be computed as :math:`x_{\mathrm{lim}} = [-|x|, +|x|]`.

    ylim : sequence or scalar
        Limits of the y-dimension of the image. If a single number is given then
        this will be computed as :math:`y_{\mathrm{lim}} = [-|y|, +|y|]`.

    npts : int
        Number of points in both axes.

    f : scalar, optional; default: 0
        Field frequency offset from the carrier to detect.

    w0_scaled : bool, optional; default: True
        Flag indicating whether the :math:`x`, :math:`y` axes
        should be scaled to the waist-size of the beam parameter
        at `node`.
    """

    def __init__(self, name, node, xlim, ylim, npts, f=0, w0_scaled=True):
        Image.__init__(self, xlim, ylim, npts, dtype=np.complex128)
        ComplexCamera.__init__(self, name, node, f=f, w0_scaled=w0_scaled)

    def get_output(self, DC, AC):
        values, is_changing = self._eval_parameters()
        sim, is_caching, freq = self._caching(is_changing, DC, AC, values["f"])

        if sim is None:
            return None
        if is_caching:
            return self._out.copy()

        node_q_map = sim.model.last_trace
        qx, qy, _ = node_q_map[self._node]

        if self.is_waist_scaled:
            x = qx.w0 * self.x
            y = qy.w0 * self.y
        else:
            x = self.x
            y = self.y

        node_id = sim.node_id(self._node)
        field_camera_output(
            DC,
            node_id,
            x,
            y,
            freq.f,
            self._cached_freqs,
            sim.homs_view,
            qx.q,
            qy.q,
            self._nr,
            sim.model.lambda0,
            sim.model.phase_config.ZERO_TEM00_GOUY,
            self.mask,
            out=self._out,
        )

        return self._out.copy()


@model_parameter("f", 0, Rebuild.Frequencies, units="Hz")
class FieldScanLine(ComplexCamera, ScanLine):
    r"""Camera for detecting a slice of the beam in terms of amplitude and phase.

    Parameters
    ----------
    name : str
        Unique name of the camera.

    node : :class:`.OpticalNode`
        Node at which to detect.

    npts : int
        Number of points in slice axis.

    direction : str
        Slice axis - i.e. 'x' for x-axis, 'y' for y-axis.

    x : scalar or array-like
        The x co-ordinate(s) of the scan-line to measure. If this is the scanning axis then it
        should be specified as a limit of this axis, i.e. a single number gives
        :math:`x_{\mathrm{axis}} \in [-x, +x]`, or a tuple of size two gives
        :math:`x_{\mathrm{axis}} \in [x[0], x[1]]`.

    y : scalar or array-like
        The y co-ordinate(s) of the scan-line to measure. If this is the scanning axis then it
        should be specified as a limit of this axis, i.e. a single number gives
        :math:`y_{\mathrm{axis}} \in [-y, +y]`, or a tuple of size two gives
        :math:`y_{\mathrm{axis}} \in [y[0], y[1]]`.

    f : scalar, optional; default: 0
        Field frequency offset from the carrier to detect.

    w0_scaled : bool, optional; default: True
        Flag indicating whether the :math:`x`, :math:`y` axes
        should be scaled to the waist-size of the beam parameter
        at `node`.
    """

    def __init__(
        self, name, node, npts, direction, x=None, y=None, f=0, w0_scaled=True
    ):
        ScanLine.__init__(self, x, y, npts, direction, dtype=np.complex128)
        ComplexCamera.__init__(self, name, node, f=f, w0_scaled=w0_scaled)

    def get_output(self, DC, AC):
        values, is_changing = self._eval_parameters()
        sim, is_caching, freq = self._caching(is_changing, DC, AC, values["f"])

        if sim is None:
            return None
        if is_caching:
            return self._out.copy()

        node_q_map = sim.model.last_trace
        qx, qy, _ = node_q_map[self._node]

        if self.is_waist_scaled:
            x = qx.w0 * self.x
            y = qy.w0 * self.y
        else:
            x = self.x
            y = self.y

        node_id = sim.node_id(self._node)
        field_line_output(
            sim,
            node_id,
            x if self.direction == "x" else y,
            y if self.direction == "x" else x,
            self.direction,
            freq.f,
            self._cached_freqs,
            sim.homs_view,
            qx.q,
            qy.q,
            self._nr,
            sim.model.lambda0,
            sim.model.phase_config.ZERO_TEM00_GOUY,
            self.mask,
            out=self._out,
        )

        return self._out.copy()


@model_parameter("x", 0, Rebuild.HOM & Rebuild.Frequencies)
@model_parameter("y", 0, Rebuild.HOM & Rebuild.Frequencies)
@model_parameter("f", 0, Rebuild.Frequencies, units="Hz")
class FieldPixel(ComplexCamera, Pixel):
    """Camera for detecting a single pixel of the beam in terms of the amplitude and phase.

    Parameters
    ----------
    name : str
        Unique name of the camera.

    node : :class:`.OpticalNode`
        Node at which to detect.

    x : scalar, optional; default: 0
        The x co-ordinate of the pixel.

    y : scalar, optional; default: 0
        The y co-ordinate of the pixel.

    f : scalar, optional; default: 0
        Field frequency offset from the carrier to detect.

    w0_scaled : bool, optional; default: True
        Flag indicating whether the :math:`x`, :math:`y` axes
        should be scaled to the waist-size of the beam parameter
        at `node`.
    """

    def __init__(self, name, node, x=0, y=0, f=0, w0_scaled=True):
        Pixel.__init__(self, x, y, dtype=np.complex128)
        ComplexCamera.__init__(self, name, node, f=f, w0_scaled=w0_scaled)

        self._changing_check.add(self.x)
        self._changing_check.add(self.y)

    def get_output(self, DC, AC):
        values, is_changing = self._eval_parameters()
        sim, is_caching, freq = self._caching(is_changing, DC, AC, values["f"])

        if sim is None:
            return None
        if is_caching:
            return self._out

        node_q_map = sim.model.last_trace
        qx, qy, _ = node_q_map[self._node]

        x = values["x"]
        y = values["y"]
        if self.is_waist_scaled:
            x *= qx.w0
            y *= qy.w0

        node_id = sim.node_id(self._node)
        self._out = field_pixel_output(
            sim,
            node_id,
            x,
            y,
            freq.f,
            self._cached_freqs,
            sim.homs_view,
            qx.q,
            qy.q,
            self._nr,
            sim.model.lambda0,
            sim.model.phase_config.ZERO_TEM00_GOUY,
            self.mask,
        )

        return self._out


def _check_limits(value):
    if isinstance(value, numbers.Number):
        value = [-abs(value), abs(value)]

    elif isinstance(value, np.ndarray):
        value = [value.min(), value.max()]

    elif hasattr(value, "__getitem__"):
        if len(value) != 2:
            raise TypeError(
                "Expected limit to be a single number or sequence of size 2 "
                f"but got a sequence of size: {len(value)}"
            )

    else:
        raise TypeError("Unrecognised type for limit value.")

    return value
