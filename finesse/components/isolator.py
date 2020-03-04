"""
Optical components performing directional suppression of beams.
"""

from dataclasses import dataclass
import enum
import logging

import numpy as np

from finesse.knm import compute_knm_matrix_bh, zero_tem00_phase, log_knm_matrix
from finesse.utilities.maths import transform_q

from finesse.components.general import Connector, InteractionType
from finesse.components.node import NodeDirection, NodeType
from finesse.element import model_parameter, Rebuild
from finesse.utilities import refractive_index


LOGGER = logging.getLogger(__name__)


class KnmIsolatorNodeDirection(enum.IntEnum):
    I12 = 1
    I21 = 2


@dataclass
class IsolatorKnmMatrices:
    K12: np.ndarray
    K21: np.ndarray


@model_parameter("S", 0.0, Rebuild.PlaneWave)
class Isolator(Connector):
    """
    A class representing an isolator optical component with a suppression
    factor.
    """

    def __init__(self, name, S=0.0):
        """
        Constructs a new `Isolator` with the specified properties.

        Parameters
        ----------
        name : str
            Name of newly created `Isolator` instance.

        S : float
            Power suppression in dB.
        """
        super().__init__(name)

        self.S = S

        self._add_port("p1", NodeType.OPTICAL)
        self.p1._add_node("i", NodeDirection.INPUT)
        self.p1._add_node("o", NodeDirection.OUTPUT)

        self._add_port("p2", NodeType.OPTICAL)
        self.p2._add_node("i", NodeDirection.INPUT)
        self.p2._add_node("o", NodeDirection.OUTPUT)

        # optic to optic couplings
        self._register_node_coupling(
            self.p1.i, self.p2.o, interaction_type=InteractionType.TRANSMISSION
        )
        self._register_node_coupling(
            self.p2.i, self.p1.o, interaction_type=InteractionType.TRANSMISSION
        )

        self._knm_logging_info = {"matrices": [], "couplings": None}  # ['K12', 'K21']

    def _on_build(self, sim):
        self.__I = np.eye(sim.nhoms, dtype=np.complex128)
        self._allocate_knm_matrices(sim)
        self.K12 = self.knm_matrices.K12
        self.K21 = self.knm_matrices.K21

    def _fill_matrix(self, sim):
        values, is_changing = self._eval_parameters()
        suppression = 10 ** (-values["S"] / 20)
        for freq in sim.frequencies:
            with sim.component_edge_fill(self, "p1.i->p2.o", freq, freq) as mat:
                mat[:] = self.K12
            with sim.component_edge_fill(self, "p2.i->p1.o", freq, freq) as mat:
                np.multiply(suppression, self.K21, out=mat[:])

    def _allocate_knm_matrices(self, sim):
        I = np.eye(sim.nhoms, dtype=np.complex128)

        self.knm_matrices = IsolatorKnmMatrices(K12=I.copy(), K21=I.copy())

    def _compute_knm_matrix_bayer_helms(self, sim, qx1, qy1, qx2, qy2, nr, Knm):
        compute_knm_matrix_bh(
            qx1,
            qy1,
            qx2,
            qy2,
            0.0,
            0.0,
            nr,
            sim.homs,
            sim.model.lambda0,
            reverse_gouy=True,
            out=Knm,
        )

    def _apply_knm_sequence(self, sim, qx1, qy1, qx2, qy2, nr1, nr2, direction):
        if direction == KnmIsolatorNodeDirection.I12:
            Knm = self.knm_matrices.K12
            nr = nr2
        elif direction == KnmIsolatorNodeDirection.I21:
            Knm = self.knm_matrices.K21
            nr = nr1

        self._compute_knm_matrix_bayer_helms(sim, qx1, qy1, qx2, qy2, nr, Knm)

        # zero the phase of TEM00 -> TEM00 coefficient
        if sim.model.phase_config.ZERO_K00:
            zero_tem00_phase(Knm, out=Knm)

    def _compute_knm_matrices(self, sim, force=False):
        if not force:
            if not self._model._trace_changed:
                LOGGER.info(
                    "No knm dependent parameters have changed, "
                    "skipping recomputation of knm matrices for:"
                    f"{self.name}"
                )
                return

        LOGGER.info(f"Computing knm matrices for: {self.name}")

        # get beam parameters
        node_q_map = sim.model.last_trace
        qx_p1o, qy_p1o, _ = node_q_map[self.p1.o]
        qx_p1i, qy_p1i, _ = node_q_map[self.p1.i]
        qx_p2o, qy_p2o, _ = node_q_map[self.p2.o]
        qx_p2i, qy_p2i, _ = node_q_map[self.p2.i]

        nr1 = refractive_index(self.p1) or None
        nr2 = refractive_index(self.p2) or None

        # compute propagations of q -> q' for each coupling
        # to be used as the input bases for computing knm
        qx_p1i_ptrns = transform_q(
            self.ABCD(self.p1.i, self.p2.o, "x"), qx_p1i.q, nr1, nr2
        )
        qy_p1i_ptrns = transform_q(
            self.ABCD(self.p1.i, self.p2.o, "y"), qy_p1i.q, nr1, nr2
        )
        qx_p2i_ptrns = transform_q(
            self.ABCD(self.p2.i, self.p1.o, "x"), qx_p2i.q, nr2, nr1
        )
        qy_p2i_ptrns = transform_q(
            self.ABCD(self.p2.i, self.p1.o, "y"), qy_p2i.q, nr2, nr1
        )

        # K12 calculations
        self._apply_knm_sequence(
            sim,
            qx_p1i_ptrns,
            qy_p1i_ptrns,
            qx_p2o.q,
            qy_p2o.q,
            nr1,
            nr2,
            KnmIsolatorNodeDirection.I12,
        )

        # K21
        self._apply_knm_sequence(
            sim,
            qx_p2i_ptrns,
            qy_p2i_ptrns,
            qx_p1o.q,
            qy_p1o.q,
            nr1,
            nr2,
            KnmIsolatorNodeDirection.I21,
        )

        matrices_to_log = self._knm_logging_info["matrices"]
        couplings_to_log = self._knm_logging_info["couplings"]
        if "K12" in matrices_to_log:
            LOGGER.info(
                log_knm_matrix(
                    self.knm_matrices.K12, sim.homs, "K12 = \n", couplings_to_log
                )
            )
        if "K21" in matrices_to_log:
            LOGGER.info(
                log_knm_matrix(
                    self.knm_matrices.K21, sim.homs, "K21 = \n", couplings_to_log
                )
            )
