"""
Optical components representing physical beamsplitters.
"""

import numpy as np
from finesse.exceptions import TotalReflectionError
from .general import CouplingType, InteractionType, NodeDirection, NodeType, Surface

class Beamsplitter(Surface):
    """
    A class representing a beamsplitter optical component with
    associated properties such as reflectivity, tuning and
    angle of incidence.
    """
    def __init__(self, name, R=None, T=None, L=None, phi=0.0, alpha=0.0, Rc=np.inf):
        """
        Constructs a new `Beamsplitter` instance with
        the specified properties.

        Parameters
        ----------
        name : str
            Name of newly created `Beamsplitter` instance.
        """
        self.alpha = alpha
        super().__init__(name, R, T, L, phi, Rc)

        self._add_port("n1", NodeType.OPTICAL)
        self.n1._add_node('i', NodeDirection.INPUT)
        self.n1._add_node('o', NodeDirection.OUTPUT)

        self._add_port("n2", NodeType.OPTICAL)
        self.n2._add_node('i', NodeDirection.INPUT)
        self.n2._add_node('o', NodeDirection.OUTPUT)

        self._add_port("n3", NodeType.OPTICAL)
        self.n3._add_node('i', NodeDirection.INPUT)
        self.n3._add_node('o', NodeDirection.OUTPUT)

        self._add_port("n4", NodeType.OPTICAL)
        self.n4._add_node('i', NodeDirection.INPUT)
        self.n4._add_node('o', NodeDirection.OUTPUT)

        # optic to optic couplings => reflections
        self._register_node_coupling(self.n1.i, self.n2.o,
                                     coupling_type=CouplingType.OPTICAL_TO_OPTICAL,
                                     interaction_type=InteractionType.REFLECTION)
        self._register_node_coupling(self.n2.i, self.n1.o,
                                     coupling_type=CouplingType.OPTICAL_TO_OPTICAL,
                                     interaction_type=InteractionType.REFLECTION)
        self._register_node_coupling(self.n3.i, self.n4.o,
                                     coupling_type=CouplingType.OPTICAL_TO_OPTICAL,
                                     interaction_type=InteractionType.REFLECTION)
        self._register_node_coupling(self.n4.i, self.n3.o,
                                     coupling_type=CouplingType.OPTICAL_TO_OPTICAL,
                                     interaction_type=InteractionType.REFLECTION)
        # optic to optic couplings => transmissions
        self._register_node_coupling(self.n1.i, self.n3.o,
                                     coupling_type=CouplingType.OPTICAL_TO_OPTICAL,
                                     interaction_type=InteractionType.TRANSMISSION)
        self._register_node_coupling(self.n2.i, self.n4.o,
                                     coupling_type=CouplingType.OPTICAL_TO_OPTICAL,
                                     interaction_type=InteractionType.TRANSMISSION)
        self._register_node_coupling(self.n3.i, self.n1.o,
                                     coupling_type=CouplingType.OPTICAL_TO_OPTICAL,
                                     interaction_type=InteractionType.TRANSMISSION)
        self._register_node_coupling(self.n4.i, self.n2.o,
                                     coupling_type=CouplingType.OPTICAL_TO_OPTICAL,
                                     interaction_type=InteractionType.TRANSMISSION)

        # mirror motion couplings
        self._add_port("mech", NodeType.MECHANICAL)
        self.mech._add_node('z')

        # optic to motion couplings
        self._register_node_coupling(self.n1.i, self.mech.z, coupling_type=CouplingType.OPTICAL_TO_MECHANICAL)
        self._register_node_coupling(self.n2.i, self.mech.z, coupling_type=CouplingType.OPTICAL_TO_MECHANICAL)
        self._register_node_coupling(self.n3.i, self.mech.z, coupling_type=CouplingType.OPTICAL_TO_MECHANICAL)
        self._register_node_coupling(self.n4.i, self.mech.z, coupling_type=CouplingType.OPTICAL_TO_MECHANICAL)
        self._register_node_coupling(self.n1.o, self.mech.z, coupling_type=CouplingType.OPTICAL_TO_MECHANICAL)
        self._register_node_coupling(self.n2.o, self.mech.z, coupling_type=CouplingType.OPTICAL_TO_MECHANICAL)
        self._register_node_coupling(self.n3.o, self.mech.z, coupling_type=CouplingType.OPTICAL_TO_MECHANICAL)
        self._register_node_coupling(self.n4.o, self.mech.z, coupling_type=CouplingType.OPTICAL_TO_MECHANICAL)
        # motion to optic couplings: phase coupling on reflection
        self._register_node_coupling(self.mech.z, self.n1.o)
        self._register_node_coupling(self.mech.z, self.n2.o)
        self._register_node_coupling(self.mech.z, self.n3.o)
        self._register_node_coupling(self.mech.z, self.n4.o)

    @property
    def alpha(self):
        """The angle of incidence of the beamsplitter (in degrees).

        :getter: Returns the beamsplitters' angle of incidence.
        :setter: Sets the angle of incidence of the beamsplitter.
        """
        return self.__alpha

    @alpha.setter
    def alpha(self, value):
        self.__alpha = value
        self.__cos_alpha = np.cos(np.radians(value))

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

        Raises
        ------
        err1 : :class:`.NodeException`
            If either `from_node` or `to_node` are not in ``self.nodes``
            or if `from_node` and `to_node` are both inputs or both outputs.

        err2 : :class:`.TotalReflectionError`
            If total reflection occurs at the beamsplitter - i.e. if :math:`\sin{\alpha_2} > 1.0`.
        """
        self._ABCD_prechecks(from_node, to_node)

        fn_space = from_node.attached_space
        tn_space = to_node.attached_space

        nr1 = 1.0 if fn_space is None else fn_space.nr
        nr2 = 1.0 if tn_space is None else tn_space.nr

        Rc = self.Rcx if direction == 'x' else self.Rcy

        alpha1 = np.radians(self.__alpha)
        # we get alpha2 from Snell's law
        if '3' in from_node.port.name or '4' in from_node.port.name:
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
            if '3' in from_node.port.name or '4' in from_node.port.name and Rc > 0.0:
                Rc *= -1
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
            if '3' in from_node.port.name or '4' in from_node.port.name: # propagation direction reversed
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
        con = list(self._registered_connections)
        for freq in sim.frequencies.values():
            np.multiply(
                self._r * self.__tuning,
                self.K12,
                out=sim[
                    (self, con[0], freq, freq)
                ][:]
            )
            np.multiply(
                self._r * self.__tuning,
                self.K21,
                out=sim[
                    (self, con[1], freq, freq)
                ][:]
            )
            np.multiply(
                self._r * self.__ctuning,
                self.K34,
                out=sim[
                    (self, con[2], freq, freq)
                ][:]
            )
            np.multiply(
                self._r * self.__ctuning,
                self.K43,
                out=sim[
                    (self, con[3], freq, freq)
                ][:]
            )
            np.multiply(
                self._it,
                self.K13,
                out=sim[
                    (self, con[4], freq, freq)
                ][:]
            )
            np.multiply(
                self._it,
                self.K24,
                out=sim[
                    (self, con[5], freq, freq)
                ][:]
            )
            np.multiply(
                self._it,
                self.K31,
                out=sim[
                    (self, con[6], freq, freq)
                ][:]
            )
            np.multiply(
                self._it,
                self.K42,
                out=sim[
                    (self, con[7], freq, freq)
                ][:]
            )
