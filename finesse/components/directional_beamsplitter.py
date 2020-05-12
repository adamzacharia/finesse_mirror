"""
Optical components performing directional redirection of beams.
"""

import logging
import numpy as np

from finesse.components.general import Connector, InteractionType
from finesse.components.node import NodeDirection, NodeType
from finesse.components.matrixfill import ConnectorWorkspace, Connections


LOGGER = logging.getLogger(__name__)


class DBSWorkspace(ConnectorWorkspace):
    def __init__(self, owner, sim, refill):
        super().__init__(owner, sim, refill, Connections(sim))


class DirectionalBeamsplitter(Connector):
    """
    Represents a directional beamsplitter optical component.

    Parameters
    ----------
    name : str
        Name of newly created directional beamsplitter.
    """

    def __init__(self, name):
        super().__init__(name)

        self._add_port("p1", NodeType.OPTICAL)
        self.p1._add_node("i", NodeDirection.INPUT)
        self.p1._add_node("o", NodeDirection.OUTPUT)

        self._add_port("p2", NodeType.OPTICAL)
        self.p2._add_node("i", NodeDirection.INPUT)
        self.p2._add_node("o", NodeDirection.OUTPUT)

        self._add_port("p3", NodeType.OPTICAL)
        self.p3._add_node("i", NodeDirection.INPUT)
        self.p3._add_node("o", NodeDirection.OUTPUT)

        self._add_port("p4", NodeType.OPTICAL)
        self.p4._add_node("i", NodeDirection.INPUT)
        self.p4._add_node("o", NodeDirection.OUTPUT)

        # optic to optic couplings
        self._register_node_coupling(
            "P1i_P3o",
            self.p1.i,
            self.p3.o,
            interaction_type=InteractionType.TRANSMISSION,
        )
        self._register_node_coupling(
            "P3i_P4o",
            self.p3.i,
            self.p4.o,
            interaction_type=InteractionType.TRANSMISSION,
        )
        self._register_node_coupling(
            "P4i_P2o",
            self.p4.i,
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
        ws = DBSWorkspace(self, sim, False)
        ws.I = np.eye(sim.nhoms, dtype=np.complex128)
        ws.set_fill_fn(self._fill_matrix)
        return ws

    def _fill_matrix(self, ws):
        for freq in ws.sim.frequencies:
            is_lower_sb = ws.sim.is_audio and (freq.audio_order < 0)
            for idx in (
                ws.connections.P1i_P3o_idx,
                ws.connections.P3i_P4o_idx,
                ws.connections.P4i_P2o_idx,
                ws.connections.P2i_P1o_idx,
            ):
                with ws.sim.component_edge_fill3(
                    ws.owner_id, idx, freq.index, freq.index, is_lower_sb,
                ) as mat:
                    mat[:] = ws.I
