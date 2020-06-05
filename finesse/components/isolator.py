"""
Optical components performing directional suppression of beams.
"""

import logging

import numpy as np

from finesse.knm import KnmMatrix

from finesse.components.modal.isolator import (
    IsolatorWorkspace,
    IsolatorConnections,
)
from finesse.components.general import Connector, InteractionType
from finesse.components.node import NodeDirection, NodeType
from finesse.element import model_parameter, Rebuild
from finesse.utilities import refractive_index

LOGGER = logging.getLogger(__name__)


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
        super().__init__(name, IsolatorConnections)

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
        # TODO (sjr) Can be smarter than this now -> add check for whether
        #            self is in sim.trace_forest.changing_components
        #            -> need to gather the changing components in TraceForest to do this
        refill = sim.trace_forest.N_trees or len(is_changing)

        ws = IsolatorWorkspace(self, sim, refill)
        # This assumes that nr1/nr2 cannot change during a simulation
        ws.nr1 = refractive_index(self.p1) or 1
        ws.nr2 = refractive_index(self.p2) or 1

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
        Is = np.eye(sim.nhoms, dtype=np.complex128)
        ws.K12 = KnmMatrix(Is.copy(), self._model, self, kdir="12")
        ws.K21 = KnmMatrix(Is.copy(), self._model, self, kdir="21")
