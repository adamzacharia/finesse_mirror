"""
A components sub-module containing classes for detecting power at
a physical point in a configuration.
"""

import numpy as np

import finesse
from finesse.components.general import Connector
from finesse.components.node import NodeDirection, NodeType
from finesse.components.matrixfill import ConnectorWorkspace
from finesse.element import model_parameter


class PhotodiodeWorkspace(ConnectorWorkspace):
    pass


@model_parameter("qeff", 1, 0)
class Photodiode(Connector):
    def __init__(self, name, *, qeff=1):
        super().__init__(name)

        self.qeff = qeff
        self._add_port("p1", NodeType.OPTICAL)
        self.p1._add_node("i", NodeDirection.INPUT)
        self.p1._add_node("o", NodeDirection.OUTPUT)

        self._add_port("p2", NodeType.ELECTRICAL)
        self.p2._add_node("i", NodeDirection.INPUT)
        self.p2._add_node("o", NodeDirection.OUTPUT)

        self._register_node_coupling("P1i_P2o", self.p1.i, self.p2.o)
        self._register_node_coupling("P2i_P1o", self.p2.i, self.p1.o)

    def _get_workspace(self, sim):
        if sim.is_audio:
            ws = PhotodiodeWorkspace(self, sim, True)
            ws.I = np.eye(sim.nhoms, dtype=np.complex128)
            ws.set_fill_fn(self._fill_matrix)
            ws.frequencies = sim.electrical_frequencies[self.p2.o].frequencies
            return ws
        else:
            return None

    def _fill_matrix(self, ws):
        for freq in ws.sim.frequencies:
            # Get the carrier HOMs for this frequency
            # E = carrier.out[carrier.field(self.p1.i, freq.audio_carrier_index)]
            E = ws.sim.DC.get_DC_out(self.p1.i, freq.audio_carrier_index)
            is_lower_sb = freq.audio_order < 0
            for efreq in ws.frequencies:
                with ws.sim.component_edge_fill3(
                    ws.owner_id,
                    ws.connections.P1i_P2o_idx,
                    freq.index,
                    efreq.index,
                    is_lower_sb,
                ) as mat:
                    mat[:] = E * ws.values.qeff


@model_parameter("qeff", 1, 0)
@model_parameter("f", None, 0)
@model_parameter("phase", 0, 0)
class Photodiode1Demod(Connector):
    def __init__(self, name, *, f=None, phase=0, qeff=1):
        super().__init__(name)
        self.f = f
        self.phase = phase
        self.qeff = qeff

        self._add_port("p1", NodeType.OPTICAL)
        self.p1._add_node("i", NodeDirection.INPUT)
        self.p1._add_node("o", NodeDirection.OUTPUT)

        self._add_port("p2", NodeType.ELECTRICAL)
        self.p2._add_node("i", NodeDirection.INPUT)
        self.p2._add_node("o", NodeDirection.OUTPUT)

        self._register_node_coupling("P1i_P2o", self.p1.i, self.p2.o)
        self._register_node_coupling("P2i_P1o", self.p2.i, self.p1.o)

    def _get_workspace(self, sim):
        if sim.is_audio:
            ws = PhotodiodeWorkspace(self, sim, True)
            ws.I = np.eye(sim.nhoms, dtype=np.complex128)
            ws.set_fill_fn(self._fill_matrix)
            ws.frequencies = sim.electrical_frequencies[self.p2.o].frequencies
            ws.dc_node_id = sim.DC.node_id(self.p1.i)
            return ws
        else:
            return None

    def _fill_matrix(self, ws):
        # 1/2 from demod gain
        factor = (
            ws.values.qeff
            * 0.5
            * np.exp(-1j * ws.values.phase * finesse.constants.DEG2RAD)
        )
        cfactor = factor.conjugate()

        # zero everything
        for f in ws.sim.frequencies:
            with ws.sim.component_edge_fill3(
                ws.owner_id,
                ws.connections.P1i_P2o_idx,
                f.index,
                0,
                False,  # conjugate ourselves here
            ) as mat:
                mat[:] = 0

        for f1 in ws.sim.DC.frequencies:
            for f2 in ws.sim.DC.frequencies:
                df = f1.f - f2.f
                if df == ws.values.f or -df == ws.values.f:
                    # from IPython import embed
                    # embed()

                    with ws.sim.component_edge_fill3(
                        ws.owner_id,
                        ws.connections.P1i_P2o_idx,
                        ws.sim.DC.frequency_info[f2.index]["audio_lower_index"],
                        0,
                        False,  # conjugate ourselves here
                    ) as mat:
                        for k in range(ws.sim.DC.model_data.num_HOMs):
                            car = ws.sim.DC.get_DC_out(self.p1.i, f1.index, k)
                            mat[:][k] += factor * car

                    with ws.sim.component_edge_fill3(
                        ws.owner_id,
                        ws.connections.P1i_P2o_idx,
                        ws.sim.DC.frequency_info[f2.index]["audio_upper_index"],
                        0,
                        False,
                    ) as mat:
                        for k in range(ws.sim.DC.model_data.num_HOMs):
                            car = ws.sim.DC.get_DC_out(self.p1.i, f1.index, k)
                            mat[:][k] += cfactor * car.conjugate()
