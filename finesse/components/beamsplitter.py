"""
Optical components representing physical beamsplitters.
"""

import numpy as np

from finesse.exceptions import TotalReflectionError
from finesse.element import model_parameter, Rebuild

from finesse.components.general import Surface, InteractionType
from finesse.components.node import NodeDirection, NodeType

# TODO (sjr) these have to be repeated currently as the descriptors
#            are not inherited from Surface
@model_parameter('R', 0.99, Rebuild.PlaneWave, "_check_R")
@model_parameter('T', 0.01, Rebuild.PlaneWave, "_check_T")
@model_parameter('L', 0.0, Rebuild.PlaneWave, "_check_L")
@model_parameter('phi', 0, Rebuild.PlaneWave, "_check_phi")
@model_parameter('Rcx', np.inf, Rebuild.HOM)
@model_parameter('Rcy', np.inf, Rebuild.HOM)
@model_parameter('xbeta', 0.0, Rebuild.HOM)
@model_parameter('ybeta', 0.0, Rebuild.HOM)
class Beamsplitter(Surface):
    """
    A class representing a beamsplitter optical component with
    associated properties such as reflectivity, tuning and
    angle of incidence.
    """
    def __init__(self,
        name,
        R=None, T=None, L=None,
        phi=0,
        alpha=0,
        Rc=np.inf,
        xbeta=0, ybeta=0
    ):
        """
        Constructs a new `Beamsplitter` instance with
        the specified properties.

        Parameters
        ----------
        name : str
            Name of newly created `Beamsplitter` instance.

        R : float, optional
            Reflectivity of the beam splitter.

        T : float, optional
            Transmissivity of the beam splitter.

        L : float, optional
            Loss of the beam splitter.

        phi : float, optional
            Microscopic tuning of the beam splitter [in degrees].

        alpha : float, optional
            Angle of incidence [in degrees].

        Rc : float, optional
            Radius of curvature [in metres], defaults to ``numpy.inf`` to
            indicate a planar surface.
        """
        self.alpha = alpha
        super().__init__(name, R, T, L, phi, Rc, xbeta, ybeta)

        self._add_port("p1", NodeType.OPTICAL)
        self.p1._add_node('i', NodeDirection.INPUT)
        self.p1._add_node('o', NodeDirection.OUTPUT)

        self._add_port("p2", NodeType.OPTICAL)
        self.p2._add_node('i', NodeDirection.INPUT)
        self.p2._add_node('o', NodeDirection.OUTPUT)

        self._add_port("p3", NodeType.OPTICAL)
        self.p3._add_node('i', NodeDirection.INPUT)
        self.p3._add_node('o', NodeDirection.OUTPUT)

        self._add_port("p4", NodeType.OPTICAL)
        self.p4._add_node('i', NodeDirection.INPUT)
        self.p4._add_node('o', NodeDirection.OUTPUT)

        # optic to optic couplings => reflections
        self._register_node_coupling(self.p1.i, self.p2.o,
                                     interaction_type=InteractionType.REFLECTION)
        self._register_node_coupling(self.p2.i, self.p1.o,
                                     interaction_type=InteractionType.REFLECTION)
        self._register_node_coupling(self.p3.i, self.p4.o,
                                     interaction_type=InteractionType.REFLECTION)
        self._register_node_coupling(self.p4.i, self.p3.o,
                                     interaction_type=InteractionType.REFLECTION)
        # optic to optic couplings => transmissions
        self._register_node_coupling(self.p1.i, self.p3.o,
                                     interaction_type=InteractionType.TRANSMISSION)
        self._register_node_coupling(self.p2.i, self.p4.o,
                                     interaction_type=InteractionType.TRANSMISSION)
        self._register_node_coupling(self.p3.i, self.p1.o,
                                     interaction_type=InteractionType.TRANSMISSION)
        self._register_node_coupling(self.p4.i, self.p2.o,
                                     interaction_type=InteractionType.TRANSMISSION)

        # mirror motion couplings
        self._add_port("mech", NodeType.MECHANICAL)
        self.mech._add_node('z')

        # optic to motion couplings
        self._register_node_coupling(self.p1.i, self.mech.z)
        self._register_node_coupling(self.p2.i, self.mech.z)
        self._register_node_coupling(self.p3.i, self.mech.z)
        self._register_node_coupling(self.p4.i, self.mech.z)
        self._register_node_coupling(self.p1.o, self.mech.z)
        self._register_node_coupling(self.p2.o, self.mech.z)
        self._register_node_coupling(self.p3.o, self.mech.z)
        self._register_node_coupling(self.p4.o, self.mech.z)
        # motion to optic couplings: phase coupling on reflection
        self._register_node_coupling(self.mech.z, self.p1.o)
        self._register_node_coupling(self.mech.z, self.p2.o)
        self._register_node_coupling(self.mech.z, self.p3.o)
        self._register_node_coupling(self.mech.z, self.p4.o)

    @property
    def alpha(self):
        """The angle of incidence of the beam splitter (in degrees).

        :getter: Returns the beam splitters angle of incidence.
        :setter: Sets the angle of incidence of the beamsplitter.
        """
        return self.__alpha

    @alpha.setter
    def alpha(self, value):
        self.__alpha = value
        self.__cos_alpha = np.cos(np.radians(value))
        self._recompute_abcd = True

    @property
    def phi(self):
        r"""The microscopic tuning of the beam splitter (in degrees).

        Also stores :math:`\exp{(2\phi i \cos{\alpha})}` for convenience.

        :getter: Returns the beam splitter tuning.
        :setter: Sets the beam splitter tuning.
        """
        return self._phi

    @phi.setter
    def phi(self, value):
        self._phi = value
        rad_phi = np.radians(self._phi)
        self.__tuning = np.exp(2j * rad_phi * self.__cos_alpha)
        self.__ctuning = self.__tuning.conj()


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
        from_node : :class:`.OpticalNode`
            Node to trace from.

        to_node : :class:`.OpticalNode`
            Node to trace to.

        direction : str, optional
            Direction of ABCD matrix computation, default is 'x' (tangential plane).

        Returns
        -------
        out : :class:`numpy.matrix`
            The ABCD matrix for the beam splitter in the given `direction`.

        Raises
        ------
        err1 : :class:`.NodeException`
            If either `from_node` or `to_node` are not in ``self.nodes``
            or if `from_node` and `to_node` are both inputs or both outputs.

        err2 : :class:`.TotalReflectionError`
            If total reflection occurs at the beamsplitter - i.e. if :math:`\sin{\alpha_2} > 1.0`.
        """
        if not self._recompute_abcd:
            stored_M = self._abcd_matrices.get((from_node, to_node, direction), None)
            if stored_M is not None:
                return stored_M

        self._ABCD_prechecks(from_node, to_node)

        fn_space = from_node.space
        tn_space = to_node.space

        nr1 = 1.0 if fn_space is None else fn_space.nr
        nr2 = 1.0 if tn_space is None else tn_space.nr

        Rc = self.Rcx.value if direction == 'x' else self.Rcy.value

        alpha1 = np.radians(self.__alpha)
        # we get alpha2 from Snell's law
        if from_node.port is self.p3 or from_node.port is self.p4:
            sin_alpha2 = (nr2/nr1)*np.sin(alpha1)
        else:
            sin_alpha2 = (nr1/nr2)*np.sin(alpha1)

        if sin_alpha2 > 1.0:
            raise TotalReflectionError("Total reflection at beamsplitter: {}, when "
                                       "tracing from {} to {}".format(self, from_node, to_node),
                                       from_node, to_node)
        alpha2 = np.arcsin(sin_alpha2)

        if self.interaction_type(from_node, to_node) == InteractionType.REFLECTION:
            nr = nr1
            if (from_node.port is self.p3 or from_node.port is self.p4) and Rc > 0.0:
                Rc *= -1
                alpha = -alpha2
            else: alpha = alpha1
            if direction == 'x': # tangential plane
                M = np.matrix(
                    [
                        [1.0, 0.0],
                        [-2.0*nr/(Rc*np.cos(alpha)), 1.0]
                    ]
                )
            else: # sagittal plane
                M = np.matrix(
                    [
                        [1.0, 0.0],
                        [-2.0*nr*np.cos(alpha)/Rc, 1.0]
                    ]
                )
            self._store_ABCD(M, from_node, to_node, direction)
            return M

        # transmission
        cos_alpha1 = np.cos(alpha1)
        cos_alpha2 = np.cos(alpha2)
        delta_n = (nr2*cos_alpha2 - nr1*cos_alpha1)/(cos_alpha1*cos_alpha2)
        if direction == 'x': # tangential plane
            _A = cos_alpha2/cos_alpha1
            _D = cos_alpha1/cos_alpha2
            # propagation direction reversed
            if from_node.port is self.p3 or from_node.port is self.p4:
                _A = _D
                _D = _A

            M = np.matrix(
                [
                    [_A, 0.0],
                    [delta_n/Rc, _D]
                ]
            )
        else: # sagittal plane
            M = np.matrix(
                [
                    [1.0, 0.0],
                    [delta_n/Rc, 1.0]
                ]
            )
        self._store_ABCD(M, from_node, to_node, direction)
        return M

    def _on_build(self, sim):
        nhom = sim.homs.shape[0]
        tmp = np.eye(nhom, dtype=np.complex128)
        self.K12 = tmp.copy()
        self.K21 = tmp.copy()
        self.K34 = tmp.copy()
        self.K43 = tmp.copy()
        self.K13 = tmp.copy()
        self.K24 = tmp.copy()
        self.K31 = tmp.copy()
        self.K42 = tmp.copy()

        self.K12_loss = np.ones(nhom, dtype=np.float64)
        self.K21_loss = np.ones(nhom, dtype=np.float64)
        self.K34_loss = np.ones(nhom, dtype=np.float64)
        self.K43_loss = np.ones(nhom, dtype=np.float64)
        self.K13_loss = np.ones(nhom, dtype=np.float64)
        self.K31_loss = np.ones(nhom, dtype=np.float64)
        self.K24_loss = np.ones(nhom, dtype=np.float64)
        self.K42_loss = np.ones(nhom, dtype=np.float64)
        for n in range(nhom):
            self.K12_loss[n] -= np.sum(np.abs(self.K12[n])**2)
            self.K21_loss[n] -= np.sum(np.abs(self.K21[n])**2)
            self.K34_loss[n] -= np.sum(np.abs(self.K34[n])**2)
            self.K43_loss[n] -= np.sum(np.abs(self.K43[n])**2)
            self.K13_loss[n] -= np.sum(np.abs(self.K13[n])**2)
            self.K31_loss[n] -= np.sum(np.abs(self.K31[n])**2)
            self.K24_loss[n] -= np.sum(np.abs(self.K24[n])**2)
            self.K42_loss[n] -= np.sum(np.abs(self.K42[n])**2)

    def _fill_matrix(self, sim, carrier=None):
        for freq in sim.frequencies:
            np.multiply(
                self._r * self.__tuning,
                self.K12,
                out=sim[(self, "p1.i->p2.o", freq, freq)][:]
            )
            np.multiply(
                self._r * self.__tuning,
                self.K21,
                out=sim[(self, "p2.i->p1.o", freq, freq)][:]
            )
            np.multiply(
                self._r * self.__ctuning,
                self.K34,
                out=sim[(self, "p3.i->p4.o", freq, freq)][:]
            )
            np.multiply(
                self._r * self.__ctuning,
                self.K43,
                out=sim[(self, "p4.i->p3.o", freq, freq)][:]
            )
            np.multiply(
                self._it,
                self.K13,
                out=sim[(self, "p1.i->p3.o", freq, freq)][:]
            )
            np.multiply(
                self._it,
                self.K24,
                out=sim[(self, "p2.i->p4.o", freq, freq)][:]
            )
            np.multiply(
                self._it,
                self.K31,
                out=sim[(self, "p3.i->p1.o", freq, freq)][:]
            )
            np.multiply(
                self._it,
                self.K42,
                out=sim[(self, "p4.i->p2.o", freq, freq)][:]
            )

            # Need to conjugate lower sideband in audio calculations
            if sim.is_audio and freq.order == -1:
                sim[(self, "p1.i->p2.o", freq, freq)][:].imag *= -1
                sim[(self, "p2.i->p1.o", freq, freq)][:].imag *= -1
                sim[(self, "p3.i->p4.o", freq, freq)][:].imag *= -1
                sim[(self, "p4.i->p3.o", freq, freq)][:].imag *= -1
                sim[(self, "p1.i->p3.o", freq, freq)][:].imag *= -1
                sim[(self, "p2.i->p4.o", freq, freq)][:].imag *= -1
                sim[(self, "p3.i->p1.o", freq, freq)][:].imag *= -1
                sim[(self, "p4.i->p2.o", freq, freq)][:].imag *= -1

    def _fill_qnoise_rhs(self, sim):
        if sim.is_modal:
            for freq in sim.frequencies:
                for k in range(sim.homs.shape[0]):
                    L1 = self.R * self.K21_loss[k] + self.T * self.K31_loss[k]
                    L2 = self.R * self.K12_loss[k] + self.T * self.K42_loss[k]
                    L3 = self.R * self.K43_loss[k] + self.T * self.K13_loss[k]
                    L4 = self.R * self.K34_loss[k] + self.T * self.K24_loss[k]
                    sim.Mq[sim.field(self.p1.o, freq.index, k)] = (L1 + self.L) / 2
                    sim.Mq[sim.field(self.p2.o, freq.index, k)] = (L2 + self.L) / 2
                    sim.Mq[sim.field(self.p3.o, freq.index, k)] = (L3 + self.L) / 2
                    sim.Mq[sim.field(self.p4.o, freq.index, k)] = (L4 + self.L) / 2
        else:
            for freq in sim.frequencies:
                sim.Mq[sim.field(self.p1.o, freq.index, 0)] = self.L / 2
                sim.Mq[sim.field(self.p2.o, freq.index, 0)] = self.L / 2
