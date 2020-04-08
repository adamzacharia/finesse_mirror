"""
Objects defining optical-cavities existing as "node-wrappers"
around components inside a cavity.
"""

from copy import deepcopy
import cmath
import math

import numpy as np

from finesse import _CONFIG

from finesse import constants
from finesse.element import ModelElement, Operation
from finesse.enums import TraceType
from finesse.gaussian import BeamParam


class Cavity(ModelElement):
    """Represents a cavity in an interferometer configuration.

    This class stores the shortest path between the start node and end node of the cavity and
    performs operations on it such as setting all the node :class:`.BeamParam` instances along the
    path.

    Parameters
    ----------
    name : str
        Name of newly created cavity.

    source_node : :class:`.OpticalNode`
        Node that the cavity path starts from.

    target_node : :class:`.OpticalNode`
        Node that the cavity path ends at, must be associated with the same component as
        `source_node`.

    via_node : :class:`.OpticalNode`, optional
        Node that the cavity path must traverse via, defaults to `None` so that no specified via
        node must be traversed.
    """

    def __init__(self, name, source_node, target_node, via_node=None):
        super().__init__(name)
        if source_node.component != target_node.component:
            raise Exception(
                "Source and target nodes must "
                "belong to the same component "
                "in a Cavity instance."
            )
        self.__source = source_node
        self.__target = target_node
        self.__via = via_node
        self.__path = None

        # physical properties
        self.__length = 0.0
        self.__rt_gouy_x = None
        self.__rt_gouy_y = None
        self.__FSR = None
        self.__power = None
        self.__loss = None
        self.__finesse = None
        self.__FWHM = None
        self.__pole = None
        self.__mode_separation_x = None
        self.__mode_separation_y = None
        self.__Sx = None
        self.__Sy = None
        self.__rt_ABCD_x = None
        self.__rt_ABCD_y = None
        self.__qx = None
        self.__qy = None
        self.__gx = None
        self.__gy = None

    @property
    def path(self):
        """Retrieves an ordered container of the cavity path.

        The return type is an :class:`.OpticalPath` instance which
        stores an underlying list of the path data.

        :getter: Returns the path of the cavity (read-only).

        See Also
        --------
        finesse.model.Model.path : Retrieves an ordered container of the path trace between two
                     specified nodes.
        """
        return self.__path

    @property
    def source(self):
        """Starting node of the cavity.

        :getter: Returns the cavity starting node (read-only).
        """
        return self.__source

    @property
    def target(self):
        """Ending node of the cavity.

        :getter: Returns the cavity ending node (read-only).
        """
        return self.__target

    @property
    def ABCD(self):
        """The round-trip ABCD matrix/matrices of the cavity.

        If the round-trip matrices are the same for both the
        tangential and sagittal planes then this returns the
        singular round-trip ABCD matrix, otherwise it returns
        a tuple of the (tangential, sagittal) round-trip matrices.

        :getter: Returns a copy of the cavity round-trip matrix/matrices (read-only).
        """
        Mx, My = self.ABCDx, self.ABCDy
        if np.allclose(Mx, My):
            return Mx

        return Mx, My

    @property
    def ABCDx(self):
        """The tangential round-trip ABCD matrix of the cavity.

        :getter: Returns a copy of the cavity round-trip matrix in the
                 tangential plane (read-only).
        """
        return self._ABCDx.eval()

    @property
    def ABCDy(self):
        """The sagittal round-trip ABCD matrix of the cavity.

        :getter: Returns a copy of the cavity round-trip matrix in the
                 sagittal plane (read-only).
        """
        return self._ABCDy.eval()

    @property
    def round_trip_length(self):
        """The round-trip length of the cavity (in metres).

        :getter: Returns the length of a single round-trip of the cavity (read-only).
        """
        return self._length.eval()

    @property
    def round_trip_gouy(self):
        r"""The accumulated round-trip Gouy phase of the cavity.

        This is given by,

        .. math::
            \psi_{\mathrm{rt}} = 2\,\arccos{\left( \mathrm{sgn}(B) \sqrt{g} \right)},

        where :math:`B` is the corresponding element of the round-trip
        ABCD matrix and :math:`g` is the cavity stability parameter
        returned by :attr:`Cavity.stability`. If the stabilities in
        the tangential and sagittal planes are different, then this property
        will return a tuple of both planes' round-trip Gouy phases.

        :getter: Returns the accumulated round-trip Gouy phase (read-only).
        """
        gouy_x, gouy_y = self.round_trip_gouy_x, self.round_trip_gouy_y
        if math.isclose(gouy_x, gouy_y):
            return gouy_x

        return gouy_x, gouy_y

    @property
    def round_trip_gouy_x(self):
        if not self.is_stable_x:
            return None

        return self._gouy_x.eval()

    @property
    def round_trip_gouy_y(self):
        if not self.is_stable_y:
            return None

        return self._gouy_y.eval()

    @property
    def power(self):
        """The round-trip power as a fraction of the incoming power.

        :getter: Returns the fractional steady-state cavity power (read-only).
        """
        return self._power.eval()

    @property
    def loss(self):
        """The round-trip loss of the cavity as a
        fraction of the incoming power.

        :getter: Returns the fractional round-trip cavity loss (read-only).
        """
        return self._loss.eval()

    @property
    def finesse(self):
        r"""The finesse of the cavity.

        This quantity is defined as,

        .. math::
            \mathcal{F} = \frac{\pi}{2\arcsin{\left(
                \frac{1 - \widetilde{l}}{2\sqrt{\widetilde{l}}}
            \right)
            }},

        where :math:`\widetilde{l} = \sqrt{1 - l}` and :math:`l`
        is the cavity loss.

        :getter: Returns the cavity finesse (read-only).
        """
        return self._finesse.eval()

    @property
    def FSR(self):
        r"""The free-spectral-range (FSR) of the cavity.

        This quantity is defined as,

        .. math::
            \mathrm{FSR} = \frac{c}{L},

        where :math:`c` is the speed of light and :math:`L` is the
        length of the cavity.

        :getter: Returns the cavity free-spectral-range (read-only).
        """
        return self._FSR.eval()

    @property
    def FWHM(self):
        r"""The cavity full-width-half-maximum (FWHM).

        This quantity is defined as,

        .. math::
            \mathrm{FWHM} = \frac{\mathrm{FSR}}{\mathcal{F}},

        where :math:`\mathcal{F}` is the cavity finesse.

        :getter: Returns the FWHM of the cavity (read-only).

        See Also
        --------
        Cavity.FSR : Free-spectral-range of a cavity.
        Cavity.finesse : Finesse of a cavity.
        """
        return self._FWHM.eval()

    @property
    def pole(self):
        r"""The pole-frequency of the cavity.

        This quantity is defined as,

        .. math::
            f_{\mathrm{pole}} = \frac{\mathrm{FWHM}}{2},

        where :math:`\mathrm{FWHM}` is the full-width-half-maximum
        of the cavity.

        :getter: Returns the cavity pole-frequency (read-only).

        See Also
        --------
        Cavity.FWHM : Full-width at half-maximum (FWHM) of a cavity.
        """
        return self._pole.eval()

    @property
    def mode_separation(self):
        r"""The mode separation frequency of the cavity.

        This is defined by,

        .. math::
            \delta f =
                \begin{cases}
                    \frac{\psi_{\mathrm{rt}}}{2\pi}
                    \Delta f, & \text{if } \psi_{\mathrm{rt}} \leq \pi\\
                    (1 - \frac{\psi_{\mathrm{rt}}}{2\pi}) \Delta f, & \text{if } \psi_{\mathrm{rt}}
                    > \pi,
                \end{cases}

        where :math:`\psi_{\mathrm{rt}}` is the accumulated round-trip Gouy phase
        and :math:`\Delta f` is the FSR of the cavity.

        :getter: Returns the mode separation frequency (read-only).
        """
        df_x, df_y = self.mode_separation_x, self.mode_separation_y
        if math.isclose(df_x, df_y):
            return df_x

        return df_x, df_y

    @property
    def mode_separation_x(self):
        if not self.is_stable_x:
            return None

        df_x = self._mode_sep_x.eval()
        if self.round_trip_gouy_x > np.pi:
            df_x = self.FSR - df_x

        return df_x

    @property
    def mode_separation_y(self):
        if not self.is_stable_y:
            return None

        df_y = self._mode_sep_y.eval()
        if self.round_trip_gouy_y > np.pi:
            df_y = self.FSR - df_y

        return df_y

    @property
    def q(self):
        r"""The eigenmode(s) of the cavity.

        If the eigenmodes for both the tangential and sagittal planes
        are equal then this will return the singular eigenmode value,
        otherwise it will return a tuple of the (tangential, sagittal)
        eigenmodes.

        The cavity eigenmode(s) :math:`q_{\mathrm{rt}}` is / are computed by solving,

        .. math::
            C q_{\mathrm{cav}}^2+(D-A)q_{\mathrm{cav}} - B = 0,

        where :math:`A`, :math:`B`, :math:`C` and :math:`D` are the elements of the
        round-trip ABCD matrix / matrices of the cavity.

        :getter: Returns the cavity eigenmode(s) (read-only).
        """
        qx, qy = self.qx, self.qy
        if qx == qy:  # this uses BeamParam.__eq__, no need to worry
            return qx

        return qx, qy

    @property
    def qx(self):
        """The eigenmode of the cavity for the tangential plane.

        .. note::
            The return value of this property is a complex number
            which can be directly passed to a :class:`.BeamParam`
            constructor to instantiate an object of this type.

        :getter: Returns the cavity's tangential plane eigenmode (read-only).
        """
        if self.has_model:
            lambda0 = self._model.lambda0
        else:
            lambda0 = _CONFIG["constants"].getfloat("lambda0")

        if self._qx is None:
            return None

        lower, upper = self._qx
        lower = lower.eval()
        upper = upper.eval()

        if lower.imag > 0.0:
            qx = lower
        elif upper.imag > 0.0:
            qx = upper
        else:
            qx = None

        if qx is None:
            return None

        return BeamParam(q=qx, wavelength=lambda0)

    @property
    def qy(self):
        """The eigenmode of the cavity for the sagittal plane.

        .. note::
            The return value of this property is a complex number
            which can be directly passed to a :class:`.BeamParam`
            constructor to instantiate an object of this type.

        :getter: Returns the cavity's sagittal plane eigenmode (read-only).
        """
        if self.has_model:
            lambda0 = self._model.lambda0
        else:
            lambda0 = _CONFIG["constants"].getfloat("lambda0")

        if self._qy is None:
            return None

        lower, upper = self._qy
        lower = lower.eval()
        upper = upper.eval()

        if lower.imag > 0.0:
            qy = lower
        elif upper.imag > 0.0:
            qy = upper
        else:
            qy = None

        if qy is None:
            return None

        return BeamParam(q=qy, wavelength=lambda0)

    @property
    def S(self):
        r"""The resolution of the cavity.

        Cavity resolution, :math:`S`, is defined by,

        .. math::
            S =
                \begin{cases}
                    \frac{\psi_{\mathrm{rt}}}{2\pi}
                    \mathcal{F}, & \text{if } \psi_{\mathrm{rt}} \leq \pi\\
                    (1 - \frac{\psi_{\mathrm{rt}}}{2\pi})
                        \mathcal{F}, & \text{if } \psi_{\mathrm{rt}} > \pi,
                \end{cases}

        where :math:`\psi_{\mathrm{rt}}` is the round-trip Gouy phase and :math:`\mathcal{F}` is the
        cavity finesse.

        :getter: Returns the cavity's resolution (read-only).
        """
        Sx, Sy = self.Sx, self.Sy
        if math.isclose(Sx, Sy):
            return Sx

        return Sx, Sy

    @property
    def Sx(self):
        if not self.is_stable_x:
            return None

        Sx = self._Sx.eval()
        if self.round_trip_gouy_x > np.pi:
            Sx = self.finesse - Sx

        return Sx

    @property
    def Sy(self):
        if not self.is_stable_y:
            return None

        Sy = self._Sy.eval()
        if self.round_trip_gouy_y > np.pi:
            Sy = self.finesse - Sy

        return Sy

    @property
    def g(self):
        r"""The stability of the cavity given by
        the :math:`g`-factor:

        .. math::
            g = \frac{A + D + 2}{4},

        where :math:`A` and :math:`D` are the relevant entries of the
        cavity round-trip ABCD matrix. The cavity is stable if the
        following condition is satisfied:

        .. math::
            0 \leq g \leq 1.

        If the :math:`g` factors for both the tangential and sagittal
        planes are equal then this property gives the singular value,
        otherwise it returns a tuple of the tangential, sagittal plane
        stabilities.

        :getter: Returns the cavity stability/stabilities (read-only).
        """
        gx, gy = self.gx, self.gy
        if math.isclose(gx, gy):
            return gx

        return gx, self.__gy

    @property
    def gx(self):
        r"""The stability of the cavity in the tagential plane given by
        the :math:`g`-factor:

        .. math::
            g_x = \frac{A_x + D_x + 2}{4},

        where :math:`A_x` and :math:`D_x` are the relevant entries of the
        cavity round-trip ABCD matrix in the tangential plane. The cavity
        is stable in this plane if the following condition is satisfied:

        .. math::
            0 \leq g_x \leq 1.

        :getter: Returns the cavity stability in the tangential plane (read-only).
        """
        return self._gx.eval()

    @property
    def gy(self):
        r"""The stability of the cavity in the sagittal plane given by
        the :math:`g`-factor:

        .. math::
            g_y = \frac{A_y + D_y + 2}{4},

        where :math:`A_y` and :math:`D_y` are the relevant entries of the
        cavity round-trip ABCD matrix in the sagittal plane. The cavity
        is stable in this plane if the following condition is satisfied:

        .. math::
            0 \leq g_y \leq 1.

        :getter: Returns the cavity stability in the sagittal plane (read-only).
        """
        return self._gy.eval()

    @property
    def is_stable(self):
        """Flag indicating whether the cavity is stable or not.

        This only returns `True` if *both* planes of the cavity eigenmode
        are stable.

        :getter: Returns `True` if `0.0 <= self.stability <= 1.0`,
                 `False` otherwise (for both tangential, sagittal planes).
        """
        return self.is_stable_x and self.is_stable_y

    @property
    def is_stable_x(self):
        gx = self.gx
        return not (gx < 0.0 or gx > 1.0)

    @property
    def is_stable_y(self):
        gy = self.gy
        return not (gy < 0.0 or gy > 1.0)

    @property
    def is_critical(self):
        return self.is_critical_x and self.is_critical_y

    @property
    def is_critical_x(self):
        gx = self.gx
        return gx == 0.0 or math.isclose(gx, 1.0)

    @property
    def is_critical_y(self):
        gy = self.gy
        return gy == 0.0 or math.isclose(gy, 1.0)

    def __symbolise_round_trip_length(self):
        self._length = 0.0
        for comp in self.__path.spaces:
            self._length += comp.L.ref

    def __symbolise_round_trip_gouy(self):
        sgn = lambda x: Operation(np.sign, x)

        Bx = self._ABCDx.B
        By = self._ABCDy.B

        self._gouy_x = 2.0 * np.arccos(sgn(Bx) * np.sqrt(self._gx))
        self._gouy_y = 2.0 * np.arccos(sgn(By) * np.sqrt(self._gy))

    def __symbolise_FSR(self):
        self._FSR = 0.5 * constants.C_LIGHT / self._length

    def __symbolise_power(self):
        power = self._model._tracer.run(
            TraceType.CAVPOWER, cavity_path=self.__path, symbolic=True
        )
        self._power = power
        self._loss = 1.0 - power

    def __symbolise_finesse(self):
        _loss = np.sqrt(1.0 - self._loss)
        self._finesse = 0.5 * np.pi / np.arcsin(0.5 * (1.0 - _loss) / np.sqrt(_loss))

    def __symbolise_FWHM(self):
        self._FWHM = self._FSR / self._finesse

    def __symbolise_pole(self):
        self._pole = 0.5 * self._FWHM

    def __symbolise_mode_separation(self):
        self._mode_sep_x = 0.5 * self._FSR * self._gouy_x / np.pi
        self._mode_sep_y = 0.5 * self._FSR * self._gouy_y / np.pi

    def __symbolise_resolution(self):
        self._Sx = 0.5 * self._finesse * self._gouy_x / np.pi
        self._Sy = 0.5 * self._finesse * self._gouy_y / np.pi

    def __symbolise_ABCD(self):
        from finesse.solutions import ABCDSolution

        Mx, My = self._model._tracer.run(
            TraceType.RT_ABCD, cavity_path=self.__path, symbolic=True,
        )

        self._ABCDx = ABCDSolution(Mx, "x", symbolic=True)
        self._ABCDy = ABCDSolution(My, "y", symbolic=True)

    def __symbolise_eigenmode(self):
        csqrt = lambda x: Operation(cmath.sqrt, x)

        for direction, ABCD in zip(["x", "y"], [self._ABCDx, self._ABCDy]):
            C = ABCD.C

            # confocal cavity - g = 0 (critical)
            if C == 0.0:
                if direction == "x":
                    self._qx = None
                else:
                    self._qy = None
                continue

            D_minus_A = ABCD.D - ABCD.A
            minus_B = -1 * ABCD.B

            sqrt_term = csqrt(D_minus_A * D_minus_A - 4 * C * minus_B)
            upper = 0.5 * (D_minus_A + sqrt_term) / C
            lower = 0.5 * (D_minus_A - sqrt_term) / C

            if direction == "x":
                self._qx = lower, upper
            else:
                self._qy = lower, upper

    def __symbolise_stability(self):
        for direction, ABCD in zip(["x", "y"], [self._ABCDx, self._ABCDy]):
            A = ABCD.A
            D = ABCD.D
            m = 0.5 * (A + D)

            if direction == "x":
                self._gx = 0.5 * (1 + m)
            else:
                self._gy = 0.5 * (1 + m)

    def initialise(self):
        """Initialises the symbolic equations of the cavity and calculates the
        cavity path from the associated model."""
        self.__path = self._model.path(self.source, self.target, self.__via)

        # Set up all the symbolic equations for each property
        self.__symbolise_ABCD()
        self.__symbolise_eigenmode()
        self.__symbolise_stability()
        self.__symbolise_round_trip_length()
        self.__symbolise_round_trip_gouy()
        self.__symbolise_power()
        self.__symbolise_finesse()
        self.__symbolise_FSR()
        self.__symbolise_FWHM()
        self.__symbolise_pole()
        self.__symbolise_mode_separation()
        self.__symbolise_resolution()
