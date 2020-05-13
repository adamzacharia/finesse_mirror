"""
Optical components performing directional suppression of beams.
"""

import logging

import numpy as np

from finesse.knm import KnmMatrix

from finesse.components.general import Connector, InteractionType
from finesse.components.node import NodeDirection, NodeType
from finesse.element import model_parameter, Rebuild

# from finesse.utilities import refractive_index

LOGGER = logging.getLogger(__name__)

from finesse.components.matrixfill import ConnectorWorkspace, Connections


# TODO (sjr) Cythonise this and use in scattering matrix code
#            following pattern of other comps (i.e. lens, mirror, etc.)
class IsolatorWorkspace(ConnectorWorkspace):
    def __init__(self, owner, sim, refill):
        super().__init__(owner, sim, refill, Connections(sim))


"""@enum.unique
class KnmIsolatorNodeDirection(enum.IntEnum):
    I12 = 1
    I21 = 2
"""


@model_parameter("S", 0.0, Rebuild.PlaneWave)
class Isolator(Connector):
    """Represents an isolator optical component with a suppression factor.

    Parameters
    ----------
    name : str
        Name of newly created isolator.

    S : float
        Power suppression in dB.
    """

    def __init__(self, name, S=0.0):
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
            "P1i_P2o",
            self.p1.i,
            self.p2.o,
            interaction_type=InteractionType.TRANSMISSION,
        )
        self._register_node_coupling(
            "P2i_P1o",
            self.p2.i,
            self.p1.o,
            interaction_type=InteractionType.TRANSMISSION,
        )

    def _get_workspace(self, sim):
        _, is_changing = self._eval_parameters()
        refill = self._model._trace_changed or len(is_changing)

        ws = IsolatorWorkspace(self, sim, refill)
        ws.Is = np.ones((sim.nhoms, 1), dtype=complex)
        self._allocate_knm_matrices(sim, ws)
        ws.set_fill_fn(self._fill_matrix)
        return ws

    def _fill_matrix(self, ws):
        values, _ = self._eval_parameters()
        suppression = 10 ** (-values["S"] / 20)

        for freq in ws.sim.frequencies:
            is_lower_sb = freq.audio_order < 0

            with ws.sim.component_edge_fill3(
                ws.owner_id,
                ws.connections.P1i_P2o_idx,
                freq.index,
                freq.index,
                is_lower_sb,
            ) as mat:
                mat[:] = ws.K12.data

            with ws.sim.component_edge_fill3(
                ws.owner_id,
                ws.connections.P2i_P1o_idx,
                freq.index,
                freq.index,
                is_lower_sb,
            ) as mat:
                np.multiply(suppression, ws.K21.data, out=mat[:])

    def _allocate_knm_matrices(self, sim, ws):
        ws.knm_matrices = {}
        ws.K12 = ws.knm_matrices["K12"] = KnmMatrix(
            ws.Is.copy(), self._model, self, kdir="12"
        )
        ws.K21 = ws.knm_matrices["K21"] = KnmMatrix(
            ws.Is.copy(), self._model, self, kdir="21"
        )

    """def _compute_knm_matrix_bayer_helms(self, sim, qx1, qy1, qx2, qy2, nr, Knm):
        compute_knm_matrix_bh(
            qx1,
            qy1,
            qx2,
            qy2,
            0.0,
            0.0,
            nr,
            sim.homs_view,
            sim.model.lambda0,
            reverse_gouy=True,
            out=Knm,
        )

    def _apply_knm_sequence(self, sim, qx1, qy1, qx2, qy2, nr1, nr2, direction):
        ws = sim.ws[self]
        if direction == KnmIsolatorNodeDirection.I12:
            Knm = ws.knm_matrices["K12"].data
            nr = nr2
        elif direction == KnmIsolatorNodeDirection.I21:
            Knm = ws.knm_matrices["K21"].data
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

        if "K12" in self.knm_logging:
            LOGGER.info("\n%s", self.K12)
        if "K21" in self.knm_logging:
            LOGGER.info("\n%s", self.K21)"""
