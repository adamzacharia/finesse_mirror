"""
Space-type objects representing physical distances between components.
"""

from dataclasses import dataclass
import enum
import logging

import numpy as np

from finesse import constants
from finesse.element import model_parameter, Rebuild
from finesse.knm import run_bayer_helms, rotate_knm_phase
from finesse.knm import log_knm_matrix
from finesse.utilities.maths import apply_ABCD as apply

from finesse.components.general import Connector, Surface, InteractionType
from finesse.components.node import NodeDirection, NodeType

LOGGER = logging.getLogger(__name__)

class KnmSpaceNodeDirection(enum.IntEnum):
    SP12 = 1
    SP21 = 2

@dataclass
class SpaceKnmMatrices:
    K12: np.ndarray
    K21: np.ndarray

    K12_bh: np.ndarray
    K21_bh: np.ndarray

@model_parameter('L', 0.0, Rebuild.HOM, "_check_L")
@model_parameter('nr', 1.0, Rebuild.HOM, "_check_nr")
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

        self._add_to_model_namespace = True
        self._namespace = '.spaces'

        self.nr = nr
        self.L = L
        self.__gouy_x = 0.0
        self.__gouy_y = 0.0

        self._add_port('p1', NodeType.OPTICAL)
        self._add_port('p2', NodeType.OPTICAL)

        # Modulation input
        self._add_port('phase_sig', NodeType.ELECTRICAL)
        self.phase_sig._add_node("i", NodeDirection.INPUT)
        self.phase_sig._add_node("o", NodeDirection.OUTPUT)

        if portA is not None and portB is not None:
            self.connect(portA, portB)

        self._knm_logging_info = {
            "matrices" : set(["K12", "K21"]),
            "couplings" : None
        }

    @property
    def gouy_x(self):
        return np.degrees(self.__gouy_x)

    @property
    def gouy_y(self):
        return np.degrees(self.__gouy_y)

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

    def _check_L(self, value):
        self._recompute_abcd = True
        if self.has_model:
            self._model._retrace_required = True

        return value

    def _check_nr(self, value):
        self._recompute_abcd = True
        if self.has_model:
            self._model._retrace_required = True
            if isinstance(self.p1.component, Surface):
                self.p1.component._recompute_abcd = True
            if isinstance(self.p2.component, Surface):
                self.p2.component._recompute_abcd = True

        return value

    def ABCD(self, from_node, to_node, direction='x', symbolic=False):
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
        out : :class:`numpy.ndarray`
            The ABCD matrix for this space object.

        Raises
        ------
        err : :class:`.NodeException`
            If either `from_node` or `to_node` are not in ``self.nodes``
            or if `from_node` and `to_node` are both inputs or both
            outputs.
        """
        if symbolic:
            raise NotImplementedError()
        if not symbolic:
            if not self._recompute_abcd:
                stored_M = self._abcd_matrices.get((from_node, to_node, direction), None)
                if stored_M is not None:
                    return stored_M

        self._ABCD_prechecks(from_node, to_node)

        L = self.L.eval()
        nr = self.nr.eval()

        underlying = [
            [1.0, L / nr],
            [0.0, 1.0]
        ]

        M = np.array(underlying)

        if not symbolic:
            self._store_ABCD(M, from_node, to_node, direction)
        return M

    def _on_build(self, sim):
        self._allocate_knm_matrices(sim)
        self._compute_knm_matrices(sim)
        self.K12 = self.knm_matrices.K12
        self.K21 = self.knm_matrices.K21

    def _set_gouy_phase(self, sim):
        # get beam parameters
        node_q_map = sim.model.last_trace
        qx_p1o, qy_p1o, _ = node_q_map[self.p1.o]
        qx_p2i, qy_p2i, _ = node_q_map[self.p2.i]

        # TODO (sjr) check which qs used here (i/o?)
        self.__gouy_x = abs(qx_p2i.gouy() - qx_p1o.gouy())
        self.__gouy_y = abs(qy_p2i.gouy() - qy_p1o.gouy())

    def _fill_matrix(self, sim, carrier=None):
        self.__Is = np.ones((sim.nhoms, 1))

        pre_factor = 2 * np.pi * self.nr.eval() * self.L.eval() / constants.C_LIGHT
        for freq in sim.frequencies:
            phi = pre_factor * freq.f

            for i, (n, m) in enumerate(sim.homs):
                for j in range(sim.nhoms):
                    gouy_x = (n + 0.5) * self.__gouy_x
                    gouy_y = (m + 0.5) * self.__gouy_y

                    c0 = np.cos(-phi + gouy_x + gouy_y)
                    s0 = np.sin(-phi + gouy_x + gouy_y)

                    a12_ij = complex(-c0, -s0)
                    a12_ij *= self.K12[i, j]

                    sim[(self, 'p1.i->p2.o', freq, freq)][i][j] = a12_ij

                    a21_ij = complex(-c0, -s0)
                    a21_ij *= self.K21[i, j]

                    sim[(self, 'p2.i->p1.o', freq, freq)][i][j] = a21_ij

        if sim.is_audio:
            if self.phase_sig.enabled:
                self._fill_space_phase_signal(sim, carrier)

    def _fill_space_phase_signal(self, sim, carrier):
        f0 = constants.C_LIGHT / sim.model.lambda0
        kc = 2 * np.pi / sim.model.lambda0  # Carrier wavenumber

        #c_p1_i = carrier.out[carrier.field(self.p1.i)]
        #c_p2_i = carrier.out[carrier.field(self.p2.i)]
        c_p1_i = carrier.get_DC_out(self.p1.i)
        c_p2_i = carrier.get_DC_out(self.p2.i)

        for freq in sim.frequencies:
            ks = kc * (1 + freq.f / f0)

            if freq.audio_order < 0:
                # Need to conjugate the carrier as we carry the conjugate of
                # the lower sideband everywhere.
                c_p1_i = c_p1_i.conj()
                c_p2_i = c_p2_i.conj()

            factor = 0.25 * (kc / ks) * np.sin(ks * self.nr * self.L.eval())
            factor *= np.exp(1j * (-np.pi / 2 + (kc + ks) * self.nr * self.L.eval()))

            np.multiply(c_p1_i * factor,
                        self.__Is,
                        out=sim[(self, "phase_sig.i->p1.o", None, freq)][:])
            np.multiply(c_p2_i * factor,
                        self.__Is,
                        out=sim[(self, "phase_sig.i->p2.o", None, freq)][:])

    def _allocate_knm_matrices(self, sim):
        I = np.eye(sim.nhoms, dtype=np.complex128)

        self.knm_matrices = SpaceKnmMatrices(
            K12=I.copy(), K21=I.copy(),
            K12_bh=I.copy(), K21_bh=I.copy()
        )

    def _compute_knm_matrix_bayer_helms(
        self, sim,
        qx1, qy1, qx2, qy2,
        nr, Knm
    ):
        run_bayer_helms(
            Knm,
            qx1, qy1, qx2, qy2,
            0.0, 0.0,
            nr,
            sim.homs,
            sim.model.lambda0,
            reverse_gouy=True
        )

    def _apply_knm_sequence(self, sim, qx1, qy1, qx2, qy2, nr, direction):
        if direction == KnmSpaceNodeDirection.SP12:
            Knm = self.knm_matrices.K12
            Knm_bh = self.knm_matrices.K12_bh
        elif direction == KnmSpaceNodeDirection.SP21:
            Knm = self.knm_matrices.K21
            Knm_bh = self.knm_matrices.K21_bh

        self._compute_knm_matrix_bayer_helms(
            sim, qx1, qy1, qx2, qy2, nr, Knm_bh
        )

        rotate_knm_phase(Knm_bh, sim.homs, turn=False, out=Knm)

    def _compute_knm_matrices(self, sim):
        if not sim.is_modal or not self._model._trace_changed:
            LOGGER.info("No knm dependent parameters have changed, skipping recomputation "
                        f"of knm matrices for: {self.name}")
            return

        LOGGER.info(f"Computing knm matrices for: {self.name}")

        # get beam parameters
        node_q_map = sim.model.last_trace
        qx_p1o, qy_p1o, _ = node_q_map[self.p1.o]
        qx_p1i, qy_p1i, _ = node_q_map[self.p1.i]
        qx_p2o, qy_p2o, _ = node_q_map[self.p2.o]
        qx_p2i, qy_p2i, _ = node_q_map[self.p2.i]

        nr = self.nr

        # compute propagations of q -> q' for each coupling
        # to be used as the input bases for computing knm
        qx_p1i_ptrns = apply(self.ABCD(self.p1.i, self.p2.o, 'x'), qx_p1i.q, nr, nr)
        qy_p1i_ptrns = apply(self.ABCD(self.p1.i, self.p2.o, 'y'), qy_p1i.q, nr, nr)
        qx_p2i_ptrns = apply(self.ABCD(self.p2.i, self.p1.o, 'x'), qx_p2i.q, nr, nr)
        qy_p2i_ptrns = apply(self.ABCD(self.p2.i, self.p1.o, 'y'), qy_p2i.q, nr, nr)

        # K12 calculations
        self._apply_knm_sequence(
            sim, qx_p1i_ptrns, qy_p1i_ptrns, qx_p2o.q, qy_p2o.q,
            nr, KnmSpaceNodeDirection.SP12
        )

        # K21 calculations
        self._apply_knm_sequence(
            sim, qx_p2i_ptrns, qy_p2i_ptrns, qx_p1o.q, qy_p1o.q,
            nr, KnmSpaceNodeDirection.SP21
        )

        matrices_to_log = self._knm_logging_info["matrices"]
        couplings_to_log = self._knm_logging_info["couplings"]
        if "K12" in matrices_to_log:
            LOGGER.info(log_knm_matrix(self.knm_matrices.K12, sim.homs, "K12 = \n", couplings_to_log))
        if "K21" in matrices_to_log:
            LOGGER.info(log_knm_matrix(self.knm_matrices.K21, sim.homs, "K21 = \n", couplings_to_log))
