"""
Optical components representing physical beamsplitters.
"""

from copy import deepcopy
import numpy as np
from .general import Connector

# TODO: could possibly add another inheritance layer to components.general
# (e.g. Dielectric) which both Mirror and Beamsplitter would inherit from
# as they have a common interface for many properties
class Beamsplitter(Connector):
    """
    A class representing a beamsplitter optical component with
    associated properties such as reflectivity, tuning and
    angle of incidence.
    """
    def __init__(self, name, R=0.5, T=0.5, phi=0, alpha=0, Rc=np.inf):
        """
        Constructs a new `Beamsplitter` instance with
        the specified properties.

        Parameters
        ----------
        name : str
            Name of newly created `Beamsplitter` instance.

        R : float, optional
            Reflectivity of the beamsplitter, default is 0.5.

        T : float, optional
            Transmittance of the beamsplitter, default is 0.5.

        phi : float, optional
            Tuning of the beamsplitter (in degrees), default is 0.0.

        alpha : float, optional
            Angle of incidence of the beamsplitter (in degrees), default is 0.0.
        """
        super().__init__(name)

        self.R = R
        self.T = T
        self.alpha = alpha
        self.phi = phi

        if hasattr(Rc, "__getitem__"):
            self.Rcx = Rc[0]
            self.Rcy = Rc[1]
        else:
            self.Rcx = Rc
            self.Rcy = Rc

        self._register_node(1, True)
        self._register_node(1, False)
        self._register_node(2, True)
        self._register_node(2, False)
        self._register_node(3, True)
        self._register_node(3, False)
        self._register_node(4, True)
        self._register_node(4, False)

        # reflections
        self._register_node_coupling('a12', 1, 2)
        self._register_node_coupling('a21', 2, 1)
        self._register_node_coupling('a34', 3, 4)
        self._register_node_coupling('a43', 4, 3)
        # transmissions
        self._register_node_coupling('a13', 1, 3)
        self._register_node_coupling('a24', 2, 4)
        self._register_node_coupling('a31', 3, 1)
        self._register_node_coupling('a42', 4, 2)

    @property
    def R(self):
        return self.__r*self.__r

    @R.setter
    def R(self, value):
        self.__r = np.sqrt(value)

    @property
    def T(self):
        return self.__t*self.__t

    @T.setter
    def T(self, value):
        self.__t = np.sqrt(value)
        self.__it = 1j * self.__t

    @property
    def alpha(self):
        return self.__alpha

    @alpha.setter
    def alpha(self, value):
        self.__alpha = value
        self.__cos_alpha = np.cos(value)

    @property
    def phi(self):
        return self.__phi

    @phi.setter
    def phi(self, value):
        self.__phi = value
        rad_phi = np.deg2rad(self.__phi)
        self.__tuning = np.exp(2j * rad_phi * self.__cos_alpha)
        self.__ctuning = self.__tuning.conj()

    @property
    def Rc(self):
        """
        The radius of curvature of the mirror in metres. If the mirror
        is astigmatic it returns both curvatures.

        Returns
        -------
        float or tuple
            if Rcx == Rcy, the radius of curvature, :math:`R_c` of the mirror.
            if Rcx != Rcy, a tuple (:math:`R_cx`, :math:`R_cy`) of the mirror.
        """
        if self.__Rcx == self.__Rcy:
            return self.__Rcx
        else:
            return (self.__Rcx, self.__Rcy)

    @Rc.setter
    def Rc(self, value):
        self.__Rcx = value
        self.__Rcy = value

    @property
    def Rcx(self): return self.__Rcx
    @Rcx.setter
    def Rcx(self, value): self.__Rcx = value

    @property
    def Rcy(self): return self.__Rcy
    @Rcy.setter
    def Rcy(self, value): self.__Rcy = value

    def ABCD(self, from_node, to_node, direction='x'):
        r"""Computes and returns the ABCD matrix of the beam splitter in
        the specified direction ('x' is the tangential plane and 'y' is
        the sagittal plane).

        The matrices for transmission and reflection are different for
        the sagittal and tangential planes (:math:`M_s` and :math:`M_t`),
        as shown below.

        Transmission through the beam splitter:
            For the tangential plane (`direction = 'x'`),

            .. math::
                M_t = \begin{pmatrix}
                          \frac{\cos{\alpha_2}}{\cos{\alpha_1}} & 0 \\
                          \frac{\Delta n}{R_c} & \frac{\cos{\alpha_1}}{\cos{\alpha_2}}
                      \end{pmatrix},

            and for the sagittal plane (`direction = 'y'`),

            .. math::
                M_s = \begin{pmatrix}
                          1 & 0 \\
                          \frac{\Delta n}{R_c} & 1
                      \end{pmatrix},

            where :math:`\alpha_1` is the angle of incidence of the beam splitter and
            :math:`\alpha_2` is given by Snell's law (:math:`n_1\sin{\alpha_1} =
            n_2\sin{\alpha_2}`). The quantity :math:`\Delta n` is given by,

            .. math::
                \Delta_n = \frac{n_2 \cos{\alpha_2} - n_1 \cos{\alpha_1}}{
                    \cos{\alpha_1} \cos{\alpha_2}
                 }.

            If the direction of propagation is reversed such that the radius of curvature
            of the beam splitter is in this direction, then the elements :math:`A` and
            :math:`D` of the tangential matrix (:math:`M_t`) are swapped.

        Reflection at a beam splitter:
            The reflection at the front surface of the beam splitter is given by,

            .. math::
                M_t = \begin{pmatrix}
                          1 & 0 \\
                          -\frac{2n_1}{R_c \cos{\alpha_1}} & 1
                      \end{pmatrix},

            for the tangential plane, and,

            .. math::
                M_s = \begin{pmatrix}
                          1 & 0 \\
                          -\frac{2n_1 \cos{\alpha_2}}{R_c} & 1
                      \end{pmatrix},

            for the sagittal plane.

            At the back surface :math:`R_c \rightarrow - R_c` and
            :math:`\alpha_1 \rightarrow - \alpha_2`.

        Parameters
        ----------
        from_node : :class:`.Node`
            Node to trace from.

        to_node : :class:`.Node`
            Node to trace to.

        direction : str, optional
            Direction of ABCD matrix computation, default is 'x' (tangential plane).

        Returns
        -------
        out : :class:`numpy.matrix`
            The ABCD matrix for the beam splitter in the given `direction`.
        """
        self._ABCD_prechecks(from_node, to_node)

        fn_space = from_node.attached_space()
        tn_space = to_node.attached_space()

        nr1 = 1.0 if fn_space is None else fn_space.nr
        nr2 = 1.0 if tn_space is None else tn_space.nr

        Rc = self.Rcx if direction == 'x' else self.Rcy

        alpha1 = deepcopy(self.__alpha)
        # we get alpha2 from Snell's law
        alpha2 = np.arcsin((nr1/nr2)*np.sin(alpha1))

        if from_node.port == to_node.port: # reflection
            nr = nr1
            if from_node.port == 2:
                Rc = -Rc
                alpha = -alpha2
            else: alpha = alpha1
            if direction == 'x': # tangential plane
                return np.matrix(
                    [
                        [1.0, 0.0],
                        [-2.0*nr/(Rc*np.cos(alpha)), 1.0]
                    ]
                )
            # sagittal plane
            return np.matrix(
                [
                    [1.0, 0.0],
                    [-2.0*nr*np.cos(alpha)/Rc, 1.0]
                ]
            )

        # transmission
        cos_alpha1 = np.cos(alpha1)
        cos_alpha2 = np.cos(alpha2)
        delta_n = (nr2*cos_alpha2 - nr1*cos_alpha1)/(cos_alpha1*cos_alpha2)
        if direction == 'x': # tangential plane
            _A = cos_alpha2/cos_alpha1
            _D = cos_alpha1/cos_alpha2
            if from_node.port == 2: # propagation direction reversed
                _A = _D
                _D = _A

            return np.matrix(
                [
                    [_A, 0.0],
                    [delta_n/Rc, _D]
                ]
            )
        # sagittal plane
        return np.matrix(
            [
                [1.0, 0.0],
                [delta_n/Rc, 1.0]
            ]
        )

    def _on_build(self, sim):
        tmp = np.eye(len(sim.homs), dtype=np.complex128)
        self.K12 = tmp.copy()
        self.K21 = tmp.copy()
        self.K34 = tmp.copy()
        self.K43 = tmp.copy()
        self.K13 = tmp.copy()
        self.K24 = tmp.copy()
        self.K31 = tmp.copy()
        self.K42 = tmp.copy()

    def _fill_matrix(self, sim):
        for freq in sim.frequencies.values():
            np.multiply(
                self.__r * self.__tuning,
                self.K12,
                out=sim[
                    (self, 'a12', freq, freq)
                ][:]
            )
            np.multiply(
                self.__r * self.__tuning,
                self.K21,
                out=sim[
                    (self, 'a21', freq, freq)
                ][:]
            )
            np.multiply(
                self.__r * self.__ctuning,
                self.K34,
                out=sim[
                    (self, 'a34', freq, freq)
                ][:]
            )
            np.multiply(
                self.__r * self.__ctuning,
                self.K43,
                out=sim[
                    (self, 'a43', freq, freq)
                ][:]
            )
            np.multiply(
                self.__it,
                self.K13,
                out=sim[
                    (self, 'a13', freq, freq)
                ][:]
            )
            np.multiply(
                self.__it,
                self.K24,
                out=sim[
                    (self, 'a24', freq, freq)
                ][:]
            )
            np.multiply(
                self.__it,
                self.K31,
                out=sim[
                    (self, 'a31', freq, freq)
                ][:]
            )
            np.multiply(
                self.__it,
                self.K42,
                out=sim[
                    (self, 'a42', freq, freq)
                ][:]
            )
