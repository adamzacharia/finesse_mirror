"""
Space-type objects representing physical distances between components.
"""

import numpy as np
import logging

from finesse import constants
from finesse.knm import run_bayer_helms, knm_phase
from finesse.utilities.maths import apply_ABCD as apply

from finesse.components.general import Connector, Surface, InteractionType
from finesse.components.node import NodeDirection, NodeType

LOGGER = logging.getLogger(__name__)


class Space(Connector):
    """
    A class representing a space between two components in the
    interferometer configuration, with a given length and index
    of refraction.
    """

    def __init__(self, name=None, portA=None, portB=None, L=0, nr=1):
        """
        Constructs a new instance of `Space` with the specified properties.

        Parameters
        ----------
        name : str, optional
            Name of newly created :class:`.Space` instance.

        portA : :class:`.Port`, optional
            Port to connect

        portB : :class:`.Port`, optional
            Port to connect

        L : float, optional
            Length of newly created :class:`.Space` instance, default is 0.0.

        nr : float, optional
            Index of refraction of newly created :class:`.Space` instance,
            default is unity.
        """
        if (portA is None) != (portB is None):
            LOGGER.warn("Can't construct a space with only one port "
                        "connected, ignoring ports.")
            portA = None
            portB = None

        if portA is not None and portA.type != NodeType.OPTICAL:
            raise Exception("PortA argument is not an optical port")
        if portB is not None and portB.type != NodeType.OPTICAL:
            raise Exception("PortB argument is not an optical port")

        if name is None:
            if portA is not None and portB is not None:
                compA = portA.component.name
                compB = portB.component.name
                name = f"{compA}_{portA.name}__{compB}_{portB.name}"
            else:
                raise ValueError("Cannot create an unconnected space without "
                                 "providing a name")

        super().__init__(name)

        self.nr = nr
        self.L = L

        self._add_port('p1', NodeType.OPTICAL)
        self._add_port('p2', NodeType.OPTICAL)

        # Modulation input
        self._add_port('phase_sig', NodeType.ELECTRICAL)
        self.phase_sig._add_node("i", NodeDirection.INPUT)
        self.phase_sig._add_node("o", NodeDirection.OUTPUT)

        if portA is not None and portB is not None:
            self.connect(portA, portB)

    def connect(self, portA, portB):
        """
        Sets the ports of this `Space`.

        Parameters
        ----------
        portA : :class:`.Port`, optional
            Port to connect

        portB : :class:`.Port`, optional
            Port to connect
        """
        # From the Space's perspective the input and output
        # nodes are swapped around for its ports
        self.p1._add_node('i', None, portA.o)
        self.p1._add_node('o', None, portA.i)
        self.p2._add_node('i', None, portB.o)
        self.p2._add_node('o', None, portB.i)

        self._register_node_coupling(
            self.p1.i,
            self.p2.o,
            interaction_type=InteractionType.TRANSMISSION,
            forced_name=f'{self.name}.p1.i->{self.name}.p2.o')
        self._register_node_coupling(
            self.p2.i,
            self.p1.o,
            interaction_type=InteractionType.TRANSMISSION,
            forced_name=f'{self.name}.p2.i->{self.name}.p1.o')

        base_conn_str = f'{self.name}.{self.phase_sig.name}.i->{self.name}'
        self._register_node_coupling(self.phase_sig.i,
                                     self.p1.o,
                                     forced_name=f'{base_conn_str}.p1.o')
        self._register_node_coupling(self.phase_sig.i,
                                     self.p2.o,
                                     forced_name=f'{base_conn_str}.p2.o')

    @property
    def L(self):
        """Length of the space (in metres).

        :getter: Returns the length of the space.
        :setter: Sets the length of the space.
        """
        return self.__L

    @L.setter
    def L(self, value):
        self.__L = value
        self._recompute_abcd = True
        if self.has_model:
            self._model._retrace_required = True

    @property
    def nr(self):
        """
        Index of refraction of the space.

        :getter: Returns the refractive index of the space.
        :setter: Sets the refractive index of the space.
        """
        return self.__nr

    @nr.setter
    def nr(self, value):
        self.__nr = value
        self._recompute_abcd = True
        # inform connected mirrors/beamsplitters that they
        # need to recompute ABCD matrices now
        if self.has_model:
            self._model._retrace_required = True
            if isinstance(self.p1.component, Surface):
                self.p1.component._recompute_abcd = True
            if isinstance(self.p2.component, Surface):
                self.p2.component._recompute_abcd = True

    def ABCD(self, from_node, to_node, direction='x'):
        r"""Computes and returns the ABCD matrix of this space
        component. This is given by,

        .. math::
            M = \begin{pmatrix}
                    1 & \frac{L}{n_r} \\
                    0 & 1
                \end{pmatrix},

        where :math:`L` is the length of the space and :math:`n_r` is
        the index of refraction.

        Parameters
        ----------
        from_node : :class:`.OpticalNode`
            Node to trace from.

        to_node : :class:`.OpticalNode`
            Node to trace to.

        direction : str, optional
            Direction of ABCD matrix computation, default is 'x'. Note
            the ABCD matrix returned is dimension-independent for a
            space, thus this method will return the same result for both
            'x' and 'y'.

        Returns
        -------
        out : :class:`numpy.matrix`
            The ABCD matrix for this space object.

        Raises
        ------
        err : :class:`.NodeException`
            If either `from_node` or `to_node` are not in ``self.nodes``
            or if `from_node` and `to_node` are both inputs or both
            outputs.
        """
        if not self._recompute_abcd:
            stored_M = self._abcd_matrices.get((from_node, to_node, direction), None)
            if stored_M is not None:
                return stored_M

        self._ABCD_prechecks(from_node, to_node)
        M = np.matrix([[1.0, self.L / self.nr], [0.0, 1.0]])
        self._store_ABCD(M, from_node, to_node, direction)
        return M

    def _on_build(self, sim):
        # TODO: ddb why doesn't this get called??
        self.__I = np.eye(sim.homs.shape[0], dtype=np.complex128)
        # TODO (sjr) K12, K21 initialisations should only happen once
        self.K12 = np.eye(sim.homs.shape[0], dtype=np.complex128)
        self.K21 = np.eye(sim.homs.shape[0], dtype=np.complex128)

    def _fill_matrix(self, sim, carrier=None):
        # TODO: ddb this should be in _on_build
        self.__I = np.eye(sim.homs.shape[0], dtype=np.complex128)

        for freq in sim.frequencies:
            a = self.__I * np.exp(
                -2j * np.pi * self.nr * self.L * freq.f / constants.C_LIGHT)
            sim[(self, 'p1.i->p2.o', freq, freq)][:] = a
            sim[(self, 'p2.i->p1.o', freq, freq)][:] = a

        if sim.is_audio:
            if self.phase_sig.enabled:
                self._fill_space_phase_signal(sim, carrier)

    def _fill_space_phase_signal(self, sim, carrier):
        f0 = constants.C_LIGHT / sim.model.lambda0
        kc = 2 * np.pi / sim.model.lambda0  # Carrier wavenumber

        c_p1_i = carrier.out[carrier.field(self.p1.i)]
        c_p2_i = carrier.out[carrier.field(self.p2.i)]

        for freq in sim.frequencies:
            ks = kc * (1 + freq.order * sim.model.fsig.f / f0)

            if freq.order < 0:
                # Need to conjugate the carrier as we carry the conjugate of
                # the lower sideband everywhere.
                c_p1_i = c_p1_i.conj()
                c_p2_i = c_p2_i.conj()

            factor = 0.25 * (kc / ks) * np.sin(ks * self.nr * self.L)
            factor *= np.exp(1j * (-np.pi / 2 + (kc + ks) * self.nr * self.L))

            np.multiply(c_p1_i * factor,
                        self.__I,
                        out=sim[(self, "phase_sig.i->p1.o", None, freq)][:])
            np.multiply(c_p2_i * factor,
                        self.__I,
                        out=sim[(self, "phase_sig.i->p2.o", None, freq)][:])

    def _make_singular_knm_matrix(
        self, sim,
        qx1, qy1, qx2, qy2,
        nr, direction,
        phase
    ):
        if direction == 1:
            run_bayer_helms(
                self.K12,
                qx1, qy1, qx2, qy2,
                0.0, 0.0,
                nr,
                sim.homs,
                sim.model.constants,
                sim.model.lambda0,
                phase
            )
        elif direction == 2:
            run_bayer_helms(
                self.K21,
                qx1, qy1, qx2, qy2,
                0.0, 0.0,
                nr,
                sim.homs,
                sim.model.constants,
                sim.model.lambda0,
                phase
            )

    def _make_knm_matrices(self, sim):
        Nhoms = sim.model.Nhoms

        if not sim.is_modal:
            #self.K12 = np.eye(Nhoms, dtype=np.complex128)
            #self.K21 = np.eye(Nhoms, dtype=np.complex128)
            return

        # get beam parameters
        node_q_map = sim.model.last_trace.data
        qx_p1o, qy_p1o, _ = node_q_map[self.p1.o]
        qx_p1i, qy_p1i, _ = node_q_map[self.p1.i]
        qx_p2o, qy_p2o, _ = node_q_map[self.p2.o]
        qx_p2i, qy_p2i, _ = node_q_map[self.p2.i]

        nr = self.nr

        # compute propagations of q -> q' for each coupling
        # to be used as the input bases for computing knm
        qx_p1i_ptrns = apply(self.ABCD(self.p1.i, self.p2.o, 'x'), qx_p1i, nr, nr)
        qy_p1i_ptrns = apply(self.ABCD(self.p1.i, self.p2.o, 'y'), qy_p1i, nr, nr)
        qx_p2i_ptrns = apply(self.ABCD(self.p2.i, self.p1.o, 'x'), qx_p2i, nr, nr)
        qy_p2i_ptrns = apply(self.ABCD(self.p2.i, self.p1.o, 'y'), qy_p2i, nr, nr)

        # TODO (sjr) see function set_k_space (line 2387 in kat_aa.c) of Finesse 2
        #            -> looks like there's some technicalities with Gouy phases to
        #               take into account here (most notably the fact that k_nmnm
        #               function is used instead of k_nmnm_new - the former applies
        #               rev_gouy function to the coupling coefficient computed before
        #               returning it)

        # compute the phase of k_0000 on transmission from port 1 to port 2
        phase_12 = knm_phase(
            0, 0, 0, 0, # (0, 0) -> (0, 0)
            qx_p1i_ptrns, qy_p1i_ptrns,
            qx_p2o, qy_p2o,
            0.0, 0.0, # zero misalignment as we're in a space
            nr,
            sim.model.constants,
            sim.model.lambda0
        )

        # compute the phase of k_0000 on transmission from port 2 to port 1
        phase_21 = knm_phase(
            0, 0, 0, 0, # (0, 0) -> (0, 0)
            qx_p2i_ptrns, qy_p2i_ptrns,
            qx_p1o, qy_p1o,
            0.0, 0.0, # zero misalignment as we're in a space
            nr,
            sim.model.constants,
            sim.model.lambda0
        )

        # TODO (sjr) should probably replace with KnmSpaceNodeDirection enum ala Mirror
        T12 = 1 # transmission direction from port 1 to port 2
        T21 = 2 # transmission direction from port 2 to port 1

        # K12
        self._make_singular_knm_matrix(
            sim, qx_p1i_ptrns, qy_p1i_ptrns, qx_p2o, qy_p2o,
            nr, T12, phase_12
        )

        # K21
        self._make_singular_knm_matrix(
            sim, qx_p2i_ptrns, qy_p2i_ptrns, qx_p1o, qy_p1o,
            nr, T21, phase_21
        )
