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
from finesse.parameter import model_parameter, Rebuild
from finesse.utilities import refractive_index

LOGGER = logging.getLogger(__name__)


@model_parameter("S", "Power suppression", 0.0, Rebuild.PlaneWave)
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
        refill = self in sim.trace_forest.changing_components or len(is_changing)

        ws = IsolatorWorkspace(self, sim, refill)
        # This assumes that nr1/nr2 cannot change during a simulation
        ws.nr1 = refractive_index(self.p1) or 1
        ws.nr2 = refractive_index(self.p2) or 1

        # Only allocate new memory for scattering matrices for the carrier
        # simulation. Audio simulation will use the carrier Knm matrices.
        if not sim.is_audio:
            self.__allocate_knm_matrices(ws)
        else:
            self.__set_audio_ws_knm_matrix_refs(ws)

        ws.set_fill_fn(self._fill_matrix)
        return ws

    def _fill_matrix(self, ws):
        values, _ = self._eval_parameters()
        suppression = 10 ** (-values["S"] / 20)

        for freq in ws.sim.frequencies:
            with ws.sim.component_edge_fill3(
                ws.owner_id, ws.connections.P1i_P2o_idx, freq.index, freq.index
            ) as mat:
                mat[:] = ws.K12.data

            with ws.sim.component_edge_fill3(
                ws.owner_id, ws.connections.P2i_P1o_idx, freq.index, freq.index,
            ) as mat:
                np.multiply(suppression, ws.K21.data, out=mat[:])

    def __allocate_knm_matrices(self, ws):
        Is = np.eye(ws.sim.nhoms, dtype=np.complex128)
        for coupling in "12", "21":
            setattr(
                ws,
                f"K{coupling}",
                KnmMatrix(Is.copy(), ws.sim.homs_view, self.name, coupling)
            )

    def __set_audio_ws_knm_matrix_refs(self, ws):
        DC = ws.sim.DC
        DC_workspaces = list(filter(lambda x: x.owner is self, DC.workspaces))
        if not DC_workspaces:
            raise RuntimeError(
                "Bug encountered! Could not find a DC simulation workspace "
                f"associated with Isolator of name {self.name}"
            )
        if len(DC_workspaces) > 1:
            raise RuntimeError(
                "Bug encountered! Found multiple workspaces in the DC simulation "
                f"associated with Isolator of name {self.name}"
            )

        DC_ws = DC_workspaces[0]

        couplings = ["12", "21"]
        for c in couplings:
            setattr(ws, f"K{c}", getattr(DC_ws, f"K{c}"))
