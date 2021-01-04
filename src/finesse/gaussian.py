"""
Gaussian beam related tools and utilities.
"""

import logging

import math
import numpy as np

from finesse.config import FinesseConfig
from finesse.cymath.gaussbeam import transform_q
from finesse.cymath.complex import ceq
from finesse.element import ModelElement
from finesse.parameter import Rebuild, model_parameter
from finesse.symbols import Symbol, FUNCTIONS
from .utilities.misc import is_iterable


LOGGER = logging.getLogger(__name__)


def transform_beam_param(ABCD, q1, nr1=1, nr2=1):
    r"""Transforms a beam parameter `q1` by the matrix `ABCD`.

    The value of the new beam parameter returned is given by the
    Kogelnik transformation,

    .. math::
        q_2 = n_{r,2} \frac{A \frac{q_1}{n_{r,1}} + B}{ C \frac{q_1}{n_{r_1}} + D},

    where :math:`A`, :math:`B`, :math:`C`, :math:`D` are the
    corresponding elements of the `ABCD` matrix, and :math:`n_{r,1}`,
    :math:`n_{r,2}` are the refractive indices of the source and target
    media respectively.

    .. note::

        The method :meth:`.Model.propagate_beam` should be preferred over this in most cases,
        as it will automatically take into account refractive indices of spaces. With that
        method, you can simply specify the input and output nodes associated with the component
        you want to transform over and get back a :class:`.PropagationSolution` instance on
        which you can find the resulting beam parameter with :meth:`.PropagationSolution.q`.

        This function is more intended for array-calculations (i.e. where `q1` is an array
        of beam parameters or complex values) and cases where `ABCD` is a manually defined
        matrix.

    Parameters
    ----------
    ABCD : :class:`numpy.ndarray`
        A 2D numpy array of shape ``(2, 2)`` containing the ABCD matrix elements. Note
        that this can be a matrix of symbolic elements or a matrix of numbers.

    q1 : complex, :class:`.BeamParam`, symbolic, array-like
        A complex number, :class:`.BeamParam` instance or complex symbolic expression,
        representing the beam parameter to be transformed by `ABCD`. This can also be
        an array of beam parameters (which in turn can be symbolic or numeric again).

    nr1 : float, symbolic
        The index of refraction of the source medium.

    nr2 : float, symbolic
        The index of refraction of the target medium.

    Returns
    -------
    out : complex, :class:`.BeamParam`, symbolic, :class:`numpy.ndarray`
        The transformed beam parameter. If `ABCD` is symbolic then a symbolic
        expression is returned. If `q1` is a :class:`.BeamParam` instance then
        a new :class:`.BeamParam` instance is returned. Note that these two
        conditions couple such that a :class:`.BeamParam` with a symbolic q
        attribute may be returned.

        If `q1` is an array of beam parameters then an array of the above types
        will be returned (dependent upon whether `q1` contains symbolic or numeric
        beam parameters).
    """
    make_bp = isinstance(q1, BeamParam)
    if make_bp:
        q1_symbolic = q1.symbolic

        wl = q1.wavelength
        q1 = q1.q
    else:
        q1_symbolic = isinstance(q1, Symbol)

    # dtype of object for ABCD indicates symbolic ABCD matrix
    if ABCD.dtype == object or q1_symbolic or isinstance(q1, np.ndarray):
        q1_factor = q1 / nr1
        A = ABCD[0][0]
        B = ABCD[0][1]
        C = ABCD[1][0]
        D = ABCD[1][1]

        q2 = nr2 * (A * q1_factor + B) / (C * q1_factor + D)
    # purely numeric so use Cython function for speed
    else:
        q2 = transform_q(ABCD, q1, nr1, nr2)

    if make_bp:
        return BeamParam(q=q2, wavelength=wl, nr=nr2)

    return q2


def ws_overlap(qp, woffset, soffset, wpts=200, spts=200):
    r"""Computes the WS phase space overlap with the primary beam parameter `qp`.

    The overlap function computed is given by,

    .. math::

        OL(W,S) = \frac{4}{W^2 W_P^2} \frac{1}{ \left( \frac{W^2 + W_P^2}{W^2 W_P^2} \right)^2 + \frac{k^2}{4}\left(S - S_P\right)^2},

    where :math:`W` and :math:`S` are the beam size and defocus, respectively, of a gaussian beam propagated
    to the same plane as the primary mode (which has :math:`W_p`, :math:`S_p`).

    .. note::
        The equation above was derived from the work in :cite:`PhysRevD.101.102005`.

    Parameters
    ----------
    qp : :class:`.BeamParam`
        The primary "mode" which overlapping modes are calculated against.

    woffset : float, sequence
        A single number, or size 2 sequence. Defines the offsets (lower, upper)
        from the primary mode beamsize to use for the W space.

    soffset : float, sequence
        A single number, or size 2 sequence. Defines the offsets (lower, upper)
        from the primary mode beamsize to use for the S space.

    wpts : int, optional; default: 200
        Number of points for the W space array.

    spts : int, optional; default: 200
        Number of points for the S space array.

    Returns
    -------
    W : :class:`numpy.ndarray`
        The W space (as a 2D grid).

    S : :class:`numpy.ndarray`
        The S space (as a 2D grid).

    OL : :class:`numpy.ndarray`
        The overlap as a function of the WS phase space (as a 2D grid).

    Examples
    --------
    In the following example, we compute the overlap to a primary mode which
    has a 6 mm beam size and a defocus of 0 m (i.e. at the waist).

    .. jupyter-execute::

        import finesse
        finesse.configure(plotting=True)

        import finesse.gaussian as gaussian
        from finesse.plotting.plot import ws_phase_space

        import matplotlib.pyplot as plt

        # Make a beam parameter with w = 6 mm, S = 0 m
        qp = gaussian.BeamParam(w=6e-3, S=0)

        # Compute the WS phase space overlap with qp, using
        # maximum offset of 1 mm in beam size and 1 cm in defocus
        W, S, OL = gaussian.ws_overlap(qp, woffset=1e-3, soffset=1e-2)

        # Now plot this as contours of overlap with custom levels
        fig, ax = ws_phase_space(
            W, S, OL,
            levels=[0.6, 0.8, 0.84, 0.88, 0.92, 0.94, 0.96, 0.98, 0.995, 0.999],
        )
    """
    if not isinstance(qp, BeamParam):
        raise TypeError("Expected argument qp to be of type BeamParam.")

    if qp.symbolic:
        LOGGER.warning(
            "Beam parameter argument 'qp' is symbolic, evaluating this "
            "parameter with current parameter values for use in ws_overlap."
        )
        qp = qp.eval()

    # Get the beam size and defocus of the primary mode
    Wp = qp.w
    Sp = qp.S
    wavelength = qp.wavelength

    if not is_iterable(woffset):
        wlim1 = wlim2 = woffset
    else:
        wlim1, wlim2 = woffset

    if not is_iterable(soffset):
        slim1 = slim2 = soffset
    else:
        slim1, slim2 = soffset

    # Construct the w (beam size), s (defocus) spaces as
    # array offsets around primary beam parameter
    w = np.linspace(Wp - wlim1, Wp + wlim2, wpts)
    s = np.linspace(Sp - slim1, Sp + slim2, spts)

    W, S = np.meshgrid(w, s)

    # Now compute the OL(W, S) function analytically
    k = 2 * np.pi / wavelength
    A = 4 / (W ** 2 * Wp ** 2)
    B = (W ** 2 + Wp ** 2) / (W ** 2 * Wp ** 2)
    C = (k / 2) * (S - Sp)

    OL = A / (B ** 2 + C ** 2)

    return W, S, OL


@model_parameter(
    "w0x", "Waist size (x)", None, Rebuild.HOM, units="m", validate="_validate_w0x"
)
@model_parameter(
    "w0y", "Waist size (y)", None, Rebuild.HOM, units="m", validate="_validate_w0y"
)
@model_parameter(
    "zx", "Distance to waist (x)", None, Rebuild.HOM, units="m", validate="_validate_zx"
)
@model_parameter(
    "zy", "Distance to waist (y)", None, Rebuild.HOM, units="m", validate="_validate_zy"
)
class Gauss(ModelElement):
    """Beam parameter at a specific node of a model."""

    def __init__(self, name, node, priority=0, **kwargs):
        super().__init__(name)

        self.__node = node
        wl, nr = self.__get_lambda0_nr()

        if "q" in kwargs:
            if len(kwargs) > 1:
                raise ValueError("Cannot specify both q and another parameter")

            qx = qy = complex(kwargs["q"])
        elif len({"qx", "qy"} & kwargs.keys()) > 0:
            if len({"qx", "qy"} & kwargs.keys()) != 2:
                raise ValueError("Must specify both qx and qy, or just q")
            elif len(kwargs) != 2:
                raise ValueError("Cannot specify qx, qy and another parameter")

            qx = complex(kwargs["qx"])
            qy = complex(kwargs["qy"])
        elif len({"w0", "z"} & kwargs.keys()) > 0:
            if len({"w0", "z"} & kwargs.keys()) != 2:
                raise ValueError("Must specify both w0 and z")
            elif len(kwargs) != 2:
                raise ValueError("Cannot specify w0, z and another parameter")

            qx = qy = BeamParam(wavelength=wl, nr=nr, **kwargs)
        elif len({"w", "Rc"} & kwargs.keys()) > 0:
            if len({"w", "Rc"} & kwargs.keys()) != 2:
                raise ValueError("Must specify both w and Rc")
            elif len(kwargs) != 2:
                raise ValueError("Cannot specify w, Rc and another parameter")

            qx = qy = BeamParam(wavelength=wl, nr=nr, w=kwargs["w"], rc=kwargs["Rc"])
        elif len({"w", "S"} & kwargs.keys()) > 0:
            if len({"w", "S"} & kwargs.keys()) != 2:
                raise ValueError("Must specify both w and S")
            elif len(kwargs) != 2:
                raise ValueError("Cannot specify w, S and another parameter")

            qx = qy = BeamParam(wavelength=wl, nr=nr, w=kwargs["w"], S=kwargs["S"])
        elif len({"wx", "Rcx", "wy", "Rcy"} & kwargs.keys()) > 0:
            if len({"wx", "Rcx", "wy", "Rcy"} & kwargs.keys()) != 4:
                raise ValueError("Must specify all of w[x|y], Rc[x|y]")
            elif len(kwargs) != 4:
                raise ValueError("Cannot specify w[x|y], Rc[x|y] and another parameter")

            qx = BeamParam(wavelength=wl, nr=nr, w=kwargs["wx"], rc=kwargs["Rcx"])
            qy = BeamParam(wavelength=wl, nr=nr, w=kwargs["wy"], rc=kwargs["Rcy"])
        elif len({"wx", "Sx", "wy", "Sy"} & kwargs.keys()) > 0:
            if len({"wx", "Sx", "wy", "Sy"} & kwargs.keys()) != 4:
                raise ValueError("Must specify all of w[x|y], S[x|y]")
            elif len(kwargs) != 4:
                raise ValueError("Cannot specify w[x|y], S[x|y] and another parameter")

            qx = BeamParam(wavelength=wl, nr=nr, w=kwargs["wx"], S=kwargs["Sx"])
            qy = BeamParam(wavelength=wl, nr=nr, w=kwargs["wy"], S=kwargs["Sy"])
        elif len({"w0x", "w0y", "zx", "zy"} & kwargs.keys()) > 0:
            if len({"w0x", "w0y", "zx", "zy"} & kwargs.keys()) != 4:
                raise ValueError("Must specify all of w0[x|y] and z[x|y]")
            elif len(kwargs) != 4:
                raise ValueError("Cannot specify w0[x|y], z[x|y] and another parameter")

            qx = BeamParam(w0=kwargs["w0x"], z=kwargs["zx"])
            qy = BeamParam(w0=kwargs["w0y"], z=kwargs["zy"])
        else:
            raise ValueError(
                "Invalid arguments to Gauss. Expected one of:\n"
                " - q\n"
                " - w0, z\n"
                " - w, Rc\n"
                " - w, S\n"
                " - qx, qy\n"
                " - w0x, zx, w0y, zy\n"
                " - wx, Rcx, wy, Rcy\n"
                " - wx, Sx, wy, Sy\n"
            )

        if not isinstance(qx, BeamParam):
            self.__qx = BeamParam(q=qx, wavelength=wl, nr=nr)
        else:
            self.__qx = qx

        if not isinstance(qy, BeamParam):
            self.__qy = BeamParam(q=qy, wavelength=wl, nr=nr)
        else:
            self.__qy = qy

        self._specified_params = kwargs

        self.w0x = self.__qx.w0
        self.zx = self.__qx.z
        self.w0y = self.__qy.w0
        self.zy = self.__qy.z

        self.priority = priority

    def __get_lambda0_nr(self):
        if self.__node.component.has_model:
            wl = self.__node._model.lambda0

            space = self.__node.space
            if space is not None:
                nr = space.nr.value
            else:
                nr = 1.0
        else:
            wl = FinesseConfig()["constants"].getfloat("lambda0")
            nr = 1.0

        return wl, nr

    @property
    def qx(self):
        """Tangential plane beam parameter.

        :getter: Returns the beam parameter in the tangential plane.
        :setter: Sets the beam parameter for the tangential plane.
        """
        return self.__qx

    @qx.setter
    def qx(self, value):
        if not isinstance(value, BeamParam):
            qx = complex(value)
            wl, nr = self.__get_lambda0_nr()

            qx = BeamParam(q=qx, wavelength=wl, nr=nr)
        else:
            qx = value

        self.__qx = qx

    @property
    def qy(self):
        """Sagittal plane beam parameter.

        :getter: Returns the beam parameter in the sagittal plane.
        :setter: Sets the beam parameter for the sagittal plane.
        """
        return self.__qy

    @qy.setter
    def qy(self, value):
        if not isinstance(value, BeamParam):
            qy = complex(value)
            wl, nr = self.__get_lambda0_nr()

            qy = BeamParam(q=qy, wavelength=wl, nr=nr)
        else:
            qy = value

        self.__qy = qy

    @property
    def node(self):
        """The optical node associated with the `Gauss` object.

        :getter: Returns the associated :class:`.OpticalNode` instance (read-only).
        """
        return self.__node

    @property
    def is_changing(self):
        """Whether the Gauss object is changing or not.

        This is used internally when initialising simulation states.
        """
        params = (self.w0x, self.w0y, self.zx, self.zy)
        return any(p.is_changing for p in params)

    @property
    def model_entry(self):
        if not self.has_model:
            return None

        return self._model.gauss_commands.get(self.node)

    def _validate_w0x(self, value):
        if not value > 0:
            raise ValueError("Waist size must be a positive number.")

        self.__qx.w0 = value
        return value

    def _validate_w0y(self, value):
        if not value > 0:
            raise ValueError("Waist size must be a positive number.")

        self.__qy.w0 = value
        return value

    def _validate_zx(self, value):
        self.__qx.z = value
        return value

    def _validate_zy(self, value):
        self.__qy.z = value
        return value


class BeamParam:
    r"""Gaussian beam complex parameter.

    This can be a symbolic beam parameter or numeric. For example,
    if :func:`transform_beam_param` is called using a symbolic ABCD
    matrix then a symbolic `BeamParam` instance will be created
    automatically.

    The wavelength of the laser beam defaults to the current value for
    ``lambda0`` in the config file being used, if it is not given as an
    argument during construction of a BeamParam.

    The index of refraction of the associated medium defaults to unity, if
    it is not given as an argument during construction of a BeamParam.

    The following are legal initialisations of a `BeamParam`
    object::

        q = BeamParam(w0=w0, z=z)
        q = BeamParam(z=z, zr=zr)
        q = BeamParam(w=w, rc=rc)
        q = BeamParam(w=w, S=S)
        q = BeamParam(q=c) # where c is a complex number or symbol

    Descriptions of these variables are as follows:

    - :math:`z` --- distance to the waist position (in metres). Negative
      values indicate a beam converging to the waist, positive is a beam
      diverging from the waist.
    - :math:`w_0` --- radius of the beam at the waist (in metres).
    - :math:`zr` --- Rayleigh range of the beam (in metres).
    - :math:`w` --- radius of the beam at the current position (in metres).
    - :math:`rc` --- radius of curvature of the wavefront (in metres).
    - :math:`S` --- curvature (or defocus) of the wavefront (in metres).
    - :math:`q` --- the complex beam parameter itself.

    The default wavelength and refractive index values can also be
    changed with (for example)::

        q = BeamParam(wavelength, nr, w0=w0, zr=zr)

    Note that BeamParam objects can also be symbolic by passing any value
    in `*args` or `**kwargs` as a symbolic expression.

    Parameters
    ----------
    wavelength : float, optional
        Wavelength of the beam light, defaults to the value given for
        ``lambda0`` in the config file being used.

    nr : float, optional
        Refractive index, defaults to unity.
    """

    def __init__(self, wavelength=None, nr=1, *args, **kwargs):
        if wavelength is not None:
            self.__lambda = wavelength
        else:
            self.__lambda = FinesseConfig()["constants"].getfloat("lambda0")
        self.__nr = nr
        self.__symbolic = False

        if len(args) == 1:
            if isinstance(args[0], Symbol):
                self.__q = args[0]
                self.__symbolic = True
            else:
                self.__q = complex(args[0])

        elif len(kwargs) == 1:
            if "q" in kwargs:
                if isinstance(kwargs["q"], Symbol):
                    self.__q = kwargs["q"]
                    self.__symbolic = True
                else:
                    self.__q = complex(kwargs["q"])
            else:
                raise Exception(
                    "Must specify: z and w0 or z and zr or rc and w or q, to define the beam "
                    "parameter"
                )

        elif len(kwargs) == 2:

            if "w0" in kwargs and "z" in kwargs:
                q = kwargs["z"] + 1j * math.pi * kwargs["w0"] ** 2 / (
                    self.__lambda / self.__nr
                )
            elif "z" in kwargs and "zr" in kwargs:
                q = kwargs["z"] + 1j * kwargs["zr"]
            elif "rc" in kwargs and "w" in kwargs:
                one_q = 1 / kwargs["rc"] - 1j * self.__lambda / (
                    math.pi * self.__nr * kwargs["w"] ** 2
                )
                q = 1 / one_q
            elif "S" in kwargs and "w" in kwargs:
                one_q = kwargs["S"] - 1j * self.__lambda / (
                    math.pi * self.__nr * kwargs["w"] ** 2
                )
                q = 1 / one_q
            else:
                raise Exception(
                    "Must specify: z and w0 or z and zr or rc and w or q, to define the beam "
                    "parameter"
                )

            self.__symbolic = any(isinstance(v, Symbol) for v in kwargs.values())

            self.__q = q
        else:
            raise Exception("Incorrect usage for BeamParam constructor")

    def __repr__(self):
        return "<%s (w0=%s, w=%s, z=%s) at %s>" % (
            self.__class__.__name__,
            self.w0,
            self.w,
            self.z,
            hex(id(self)),
        )

    @property
    def symbolic(self):
        """Flag indicating whether the beam parameter is a symbolic object.

        :getter: True if symbolic, false otherwise (read-only).
        """
        return self.__symbolic

    def depends_on(self):
        """A list of the model parameters that the symbolic beam parameter depends upon.

        If this beam parameter is not symbolic, then an empty list is returned.
        """
        if not self.symbolic:
            return []

        return self.q.parameters()

    def eval(self, as_bp=True, subs=None):
        """Evaluate the symbolic beam parameter. Parameter substitutions
        can be performed via the substitution dict `subs`.

        Note that this simply returns :attr:`BeamParam.q` if this is not symbolic.

        Parameters
        ----------
        as_bp : bool, optional; default: True
            Flag indicating whether to return result as a :class:`.BeamParam` instance.

        subs : dict, optional; default: None
            Dictionary of parameter substitutions.
        """
        if not self.symbolic:
            q = self.q
        else:
            q = self.q.eval(subs=subs)
            as_bp &= not isinstance(q, np.ndarray)

        if as_bp:
            return BeamParam(wavelength=self.wavelength, q=q, nr=self.nr)

        return q

    @property
    def wavelength(self):
        """The wavelength of the beam (in metres).

        :getter: Returns the wavelength of the beam.
        :setter: Sets the wavelength of the beam.
        """
        return self.__lambda

    @wavelength.setter
    def wavelength(self, value):
        self.__lambda = value

    @property
    def nr(self):
        """The refractive index associated with
        the `BeamParam`.

        :getter: Returns the index of refraction.
        :setter: Sets the index of refraction.
        """
        return self.__nr

    @nr.setter
    def nr(self, value):
        self.__nr = value

    @property
    def q(self):
        """The complex beam parameter value (:math:`q`).

        :getter: Returns the complex beam parameter value.
        """
        return self.__q

    @property
    def z(self):
        """The relative distance to the waist of
        the beam (in metres).

        :getter: Returns the relative distance to the waist.
        :setter: Sets the relative distance to the waist.
        """
        if self.__symbolic:
            return self.__q.real()

        return self.__q.real

    @z.setter
    def z(self, value):
        if self.__symbolic:
            self.__q = value + 1j * self.zr
        else:
            self.__q = complex(1j * self.zr + float(value))

    @property
    def zr(self):
        """The Rayleigh range (:math:`z_R`) of the
        beam (in metres).

        :getter: Returns the Rayleigh range.
        :setter: Sets the Rayleigh range.
        """
        if self.__symbolic:
            return self.__q.imag()

        return self.__q.imag

    @zr.setter
    def zr(self, value):
        if self.__symbolic:
            self.__q = self.z + 1j * value
        else:
            self.__q = complex(self.z + 1j * float(value))

    @property
    def w(self):
        r"""The radius of the beam, :math:`w`, in metres.

        Computed as,

        .. math::

            w = |q|\,\sqrt{\frac{\lambda}{n_r \pi z_R}},

        where :math:`q` is the complex beam parameter (given by :attr:`BeamParam.q`),
        :math:`\lambda` is the beam wavelength (given by :attr:`BeamParam.wavelength`),
        :math:`n_r` is the refractive index of the associated medium (given by
        :attr:`BeamParam.nr`) and :math:`z_R` is the Rayleigh range (given by
        :attr:`BeamParam.zr`, or :attr:`BeamParam.imag`).

        :getter: Returns the radius, often denoted as "beam-size", of the beam (read-only).
        """
        return np.abs(self.__q) * np.sqrt(
            self.__lambda / (self.__nr * math.pi * self.zr)
        )

    @property
    def divergence(self):
        r"""Divergence of the beam.

        The divergence is defined as,

        .. math::

            d = \frac{\lambda}{w_0 \pi},

        where :math:`\lambda` is the wavelength and :math:`w_0`
        is the waist size of the beam.

        :getter: Returns the beam divergence (read-only).
        """
        return self.wavelength / (self.w0 * np.pi)

    @property
    def w0(self):
        r"""The radius of the waist, :math:`w_0`, of the beam, in metres.

        Computed as,

        .. math::

            w_0 = \sqrt{\frac{z_R \lambda}{n_r \pi}},

        where :math:`z_R` is the Rayleigh range (given by :attr:`BeamParam.zr`,
        or :attr:`BeamParam.imag`), :math:`\lambda` is the beam wavelength (given
        by :attr:`BeamParam.wavelength`) and :math:`n_r` is the refractive index of
        the associated medium (given by :attr:`BeamParam.nr`).

        :getter: Returns the beam waist-size.
        :setter: Sets the beam waist-size.
        """
        return np.sqrt(self.zr * self.__lambda / (self.__nr * math.pi))

    @w0.setter
    def w0(self, value):
        if self.__symbolic:
            self.__q = self.z + 1j * value ** 2 * (self.__nr * math.pi) / self.__lambda
        else:
            self.__q = complex(
                self.z + 1j * value ** 2 * (self.__nr * math.pi) / self.__lambda
            )

    @property
    def Rc(self):
        r"""Radius of curvature, :math:`R_c`, of the beam, in metres.

        Computed as,

        .. math::

            R_c = z \left(1 + \left(\frac{z_R}{z}\right)^2\right),

        where :math:`z` is the distance to the waist position (given by
        :attr:`BeamParam.z`, or :attr:`BeamParam.real`) and :math:`z_R` is
        the Rayleigh range (given by :attr:`BeamParam.zr`, or :attr:`BeamParam.imag`).

        Note that if :math:`z = 0` then this will return inf.

        :getter: Returns the beams' radius of curvature (read-only).
        """
        if not self.z:
            return np.inf

        return self.z * (1 + (self.zr / self.z) ** 2)

    @property
    def S(self):
        r"""Defocus (wavefront curvature), :math:`S`, of the Gaussian beam, equivalent to
        the reciprocal of :attr:`BeamParam.Rc`.

        Computed as,

        .. math::

            S = \frac{z}{z^2 + z_R^2},

        where :math:`z` is the distance to the waist position (given by
        :attr:`BeamParam.z`, or :attr:`BeamParam.real`) and :math:`z_R` is
        the Rayleigh range (given by :attr:`BeamParam.zr`, or :attr:`BeamParam.imag`).

        :getter: Returns the defocus of the beam parameter (read-only).
        """
        return self.z / (self.z * self.z + self.zr * self.zr)

    def __make_q_from_args(
        self, z=None, wavelength=None, nr=None, w0=None, return_modified_args=False
    ):
        if z is None:
            z = self.z
        else:
            z = np.array(z)

        if wavelength is None:
            wavelength = self.wavelength
        else:
            wavelength = np.array(wavelength)

        if nr is None:
            nr = self.nr
        else:
            nr = np.array(nr)

        if w0 is None:
            w0 = self.w0
        else:
            w0 = np.array(w0)

        q = z + 1j * math.pi * w0 ** 2 / (wavelength / nr)

        if not return_modified_args:
            return q

        return q, z, wavelength, nr, w0

    def beamsize(self, z=None, wavelength=None, nr=None, w0=None):
        """Computes the radius of the beam as a function of any of the
        dependent arguments.

        Calling this method with no arguments is equivalent to
        accessing :attr:`BeamParam.w`.

        Parameters
        ----------
        z : float, optional
            Distance along optical axis relative to waist, defaults
            to :attr:`BeamParam.z` for this beam parameter.

        wavelength : float, optional
            Wavelength of the beam to use, defaults to :attr:`BeamParam.wavelength`
            for this beam parameter.

        nr : float, optional
            Refractive index to use, defaults to :attr:`BeamParam.nr` for
            this beam parameter.

        w0 : float, optional
            Waist-size of the beam, defaults :attr:`BeamParam.w0` for this
            beam parameter.

        Returns
        -------
        The radius of the beam using the specified properties.
        """
        q, _, wavelength, nr, _ = self.__make_q_from_args(
            z, wavelength, nr, w0, return_modified_args=True
        )

        if self.symbolic:
            zr_ = q.imag()
        else:
            zr_ = q.imag

        return np.abs(q) * np.sqrt(wavelength / (nr * math.pi * zr_))

    def gouy(self, z=None, wavelength=None, nr=None, w0=None):
        """Computes the Gouy-phase as a function of any of the
        dependent arguments.

        Parameters
        ----------
        z : float, optional
            Distance along optical axis relative to waist, defaults
            to :attr:`BeamParam.z` for this beam parameter.

        wavelength : float, optional
            Wavelength of the beam to use, defaults to :attr:`BeamParam.wavelength`
            for this beam parameter.

        nr : float, optional
            Refractive index to use, defaults to :attr:`BeamParam.nr` for
            this beam parameter.

        w0 : float, optional
            Waist-size of the beam, defaults :attr:`BeamParam.w0` for this
            beam parameter.

        Returns
        -------
        The accumulated Gouy phase using the specified properties.
        """
        q = self.__make_q_from_args(z, wavelength, nr, w0)

        if self.symbolic:
            atan2 = FUNCTIONS["arctan2"]
            z_ = q.real()
            zr_ = q.imag()
        else:
            atan2 = np.arctan2
            z_ = q.real
            zr_ = q.imag

        return atan2(z_, zr_)

    def roc(self, z=None, wavelength=None, nr=None, w0=None):
        """Radius of curvature of the beam as a function of any of the
        dependent arguments.

        Calling this method with no arguments is equivalent to
        accessing :attr:`BeamParam.Rc`.

        Parameters
        ----------
        z : float, optional
            Distance along optical axis relative to waist, defaults
            to :attr:`BeamParam.z` for this beam parameter.

        wavelength : float, optional
            Wavelength of the beam to use, defaults to :attr:`BeamParam.wavelength`
            for this beam parameter.

        nr : float, optional
            Refractive index to use, defaults to :attr:`BeamParam.nr` for
            this beam parameter.

        w0 : float, optional
            Waist-size of the beam, defaults :attr:`BeamParam.w0` for this
            beam parameter.

        Returns
        -------
        Radius of curvature of the beam using the specified properties.
        """
        q = self.__make_q_from_args(z, wavelength, nr, w0)

        if self.symbolic:
            z_ = q.real()
            zr_ = q.imag()
        else:
            z_ = q.real
            zr_ = q.imag

        return z_ * (1 + (zr_ / z_) ** 2)

    def curvature(self, z=None, wavelength=None, nr=None, w0=None):
        """Curvature of the beam wavefront as a function of any of the
        dependent arguments.

        Calling this method with no arguments is equivalent to
        accessing :attr:`BeamParam.S`.

        Parameters
        ----------
        z : float, optional
            Distance along optical axis relative to waist, defaults
            to :attr:`BeamParam.z` for this beam parameter.

        wavelength : float, optional
            Wavelength of the beam to use, defaults to :attr:`BeamParam.wavelength`
            for this beam parameter.

        nr : float, optional
            Refractive index to use, defaults to :attr:`BeamParam.nr` for
            this beam parameter.

        w0 : float, optional
            Waist-size of the beam, defaults :attr:`BeamParam.w0` for this
            beam parameter.

        Returns
        -------
        Curvature of the beam using the specified properties.
        """
        q = self.__make_q_from_args(z, wavelength, nr, w0)

        if self.symbolic:
            z_ = q.real()
            zr_ = q.imag()
        else:
            z_ = q.real
            zr_ = q.imag

        return z_ / (z_ * z_ + zr_ * zr_)

    @staticmethod
    def overlap(q1, q2):
        r"""
        Computes the projection from one beam parameter to another to give a measure of the
        overlap between the two beam parameters. The quantity computed is,

        .. math::
            \mathcal{O} = \frac{4|\Im{\{q_1\}}\,\Im{\{q_2\}}|}{|q_1^* - q_2|^2}.

        The return values is :math:`\mathcal{O} \in [0, 1]`, where 0 implies complete
        mode mismatch and 1 indicates full mode matching.

        This function was provided by Paul Fulda and Antonio Perreca, which came originally
        from Chris Mueller.

        Parameters
        ----------
        q1 : :class:`.BeamParam`, complex, array-like
            First beam parameter. Note that this can be a numeric or symbolic beam parameter,
            a complex number or an array of complex values.

        q2 : :class:`.BeamParam`
            Second beam parameter. Note that this can be a numeric or symbolic beam parameter,
            a complex number or an array of complex values.

        Returns
        -------
        overlap : float, array-like, :class:`.Symbol`
            The overlap between `q1` and `q2` as defined above.
        """
        if isinstance(q1, BeamParam):
            q1_q = q1.q
        else:
            q1_q = q1

        if isinstance(q2, BeamParam):
            q2_q = q2.q
        else:
            q2_q = q2

        return np.abs(4 * q1_q.imag * q2_q.imag) / np.abs(q1_q.conjugate() - q2_q) ** 2

    @staticmethod
    def mismatch(q1, q2):
        r"""
        Computes the mode mismatch via an alternate form of :math:`1 - \mathcal{O}`, where
        :math:`\mathcal{O}` is the overlap (see :meth:`BeamParam.overlap`).

        This method is less susceptible to floating point errors than simply :math:`1 - \mathcal{O}`
        for very small mismatches. The exact form of the quantity computed is,

        .. math::
            \mathcal{M} = \frac{|q_1 - q_2|^2}{|q_1 - q_2^*|^2}.

        The return value is :math:`\mathcal{M} \in [0, 1]`, where 0 implies full mode matching
        and 1 indicates complete mode mismatch.

        Parameters
        ----------
        q1 : :class:`.BeamParam`
            First beam parameter. Note that this can be a numeric or symbolic beam parameter,
            a complex number or an array of complex values.

        q2 : :class:`.BeamParam`
            Second beam parameter. Note that this can be a numeric or symbolic beam parameter,
            a complex number or an array of complex values.

        Returns
        -------
        mismatch : float, array-like, :class:`.Symbol`
            The mismatch between `q1` and `q2` as defined above.
        """
        if isinstance(q1, BeamParam):
            q1_q = q1.q
        else:
            q1_q = q1

        if isinstance(q2, BeamParam):
            q2_q = q2.q
        else:
            q2_q = q2

        return np.abs(q1_q - q2_q) ** 2 / np.abs(q1_q - q2_q.conjugate()) ** 2

    @staticmethod
    def overlap_contour(q1, M, t):
        """
        This function returns a set of beam parameters that are mismatched to q1 by
        an overlap M. There are multiple beam parameters that can be X% overlapped
        with one particular q value. This function is parameterised with t from 0
        to 2pi, which can provide all the possible beam parameters that are M% mismatched.

        q1 - reference beam parameter
        M  - Mismatch factor (1-overlap) [0 -> 1]
        t  - Selection parameter [0 -> 2pi]

        Examples
        --------
        Plots the contours of mismatch for 0.1% and 1% from some initial q value::

            import numpy as np
            import matplotlib.pyplot as plt
            import finesse

            qin = finesse.BeamParam(w0=1e-3, z=20)
            t = np.linspace(0, 2*np.pi, 100)

            # use vectorised functions to select a cerain property of the beam paramters
            vx  = np.vectorize(lambda q: q.z)
            vy  = np.vectorize(lambda q: q.w/1e-3)

            for mm in [1e-3, 2e-2]:
                mmc = finesse.BeamParam.overlap_contour(qin, mm, t)

                plt.text(vx(mmc[20]), vy(mmc[20]), "%1.1f%%" % ((mm*100)),alpha=0.5, fontsize=8)
                l, = plt.plot(vx(mmc),     vy(mmc),     ls='--', alpha=0.2, zorder=-10, c='k')

            plt.show()

        """
        from numpy import vectorize

        assert M < 1 and M >= 0
        assert q1.imag > 0

        vbp = vectorize(lambda x: BeamParam(q1.wavelength, q1.nr, x))

        z1 = np.real(q1)
        zR1 = np.imag(q1)
        r = (2 * np.sqrt(M) * zR1) / (1 - M)
        y0 = ((M + 1) * zR1) / (1 - M)
        x0 = z1
        q2 = r * np.cos(t) + x0 + 1j * (r * np.sin(t) + y0)

        return vbp(q2)

    def conjugate(self):
        """Computes and returns the complex conjugate of the beam parameter.

        Returns
        -------
        q_conj : :class:`.BeamParam`
            The complex conjugate of this `BeamParam` instance.
        """
        return BeamParam(self.wavelength, self.nr, self.q.conjugate())

    def __abs__(self):
        return abs(self.q)

    def __complex__(self):
        return self.q

    def __str__(self):
        return str(self.q)

    def __mul__(self, a):
        return BeamParam(self.wavelength, self.nr, q=self.__q * a)

    def __imul__(self, a):
        self.__q *= a
        return self

    __rmul__ = __mul__

    def __add__(self, a):
        return BeamParam(self.wavelength, self.nr, self.q + a)

    def __iadd__(self, a):
        self.__q += complex(a)
        return self

    __radd__ = __add__

    def __sub__(self, a):
        return BeamParam(self.wavelength, self.nr, self.q - a)

    def __isub__(self, a):
        self.__q -= a
        return self

    def __rsub__(self, a):
        return BeamParam(self.wavelength, self.nr, a - self.q)

    def __div__(self, a):
        return BeamParam(self.wavelength, self.nr, self.q / a)

    def __truediv__(self, a):
        if isinstance(a, BeamParam):
            return BeamParam(self.wavelength, self.nr, self.q / a.q)

        return BeamParam(self.wavelength, self.nr, self.q / a)

    def __idiv__(self, a):
        self.__q /= a
        return self

    def __pow__(self, q):
        return BeamParam(self.wavelength, self.nr, self.q ** q)

    def __neg__(self):
        return BeamParam(self.wavelength, self.nr, -self.q)

    def __eq__(self, q):
        if q is None:
            return False

        if self.symbolic:
            if isinstance(q, Symbol) or (isinstance(q, BeamParam) and q.symbolic):
                return np.allclose(self.eval(), q.eval())

            return ceq(complex(q), self.eval())

        return ceq(complex(q), self.q)

    @property
    def real(self):
        """The real part of the complex beam parameter, equal to
        the relative distance to the beam waist (in metres).

        :getter: Returns the real part of the beam parameter.
        :setter: Sets the real part of the beam parameter.
        """
        return self.z

    @real.setter
    def real(self, value):
        self.z = value

    @property
    def imag(self):
        """The imaginary part of the complex beam parameter, equal
        to the Rayleigh range :math:`z_R` of the beam (in metres).

        :getter: Returns the imaginary part of the beam parameter.
        :setter: Sets the imaginary part of the beam parameter.
        """
        return self.zr

    @imag.setter
    def imag(self, value):
        self.zr = value

    def reverse(self):
        """Returns the reversed beam parameter.

        This is the beam parameter with the sign of the distance to waist flipped,
        i.e. :math:`q_r = -q^*` where :math:`q_r` is the reversed beam parameter.

        Returns
        -------
        q_r : :class:`BeamParam`
            The reverse of this beam parameter.
        """
        return BeamParam(self.wavelength, self.nr, -1.0 * self.q.conjugate())
