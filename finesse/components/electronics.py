import numpy as np

from finesse.components.general import Connector
from finesse.components.matrixfill import ConnectorWorkspace
from finesse.components.node import NodeDirection, NodeType
from finesse.element import model_parameter


class FilterWorkspace(ConnectorWorkspace):
    pass


@model_parameter("gain", 1, 0)
class ZPKNodeActuator(Connector):
    def __init__(self, name, mechanical_node, gain=1, z=[], p=[], k=1):
        super().__init__(name)

        if mechanical_node.type is not NodeType.MECHANICAL:
            raise Exception("Actuation must be on a mechanical node.")

        self.gain = gain
        self.z = z
        self.p = p
        self.k = k

        self.__node = mechanical_node

        self._add_port("p1", NodeType.ELECTRICAL)
        self.p1._add_node("i", NodeDirection.INPUT)
        self.p1._add_node("o", NodeDirection.OUTPUT)

        self._add_port("mech", NodeType.MECHANICAL)
        self.mech._add_node("actuation", None, mechanical_node)

        self._register_node_coupling("P1_ACT", self.p1.i, mechanical_node)

    def _get_workspace(self, sim):
        if sim.is_audio:
            refill = sim.model.fsig.f.is_changing or any(
                p.is_changing for p in self.parameters
            )
            ws = FilterWorkspace(self, sim, refill)
            ws.set_fill_fn(self.fill)
            ws.frequencies = sim.electrical_frequencies[self.p1.i].frequencies
            return ws
        else:
            return None

    def fill(self, ws):
        for _ in ws.frequencies:
            # Assumes only couples to first mech frequency
            with ws.sim.component_edge_fill3(
                ws.owner_id, ws.connections.P1_ACT_idx, _.index, 0, False,
            ) as mat:
                mat[:] = ws.values.gain


@model_parameter("gain", 1, 0)
class GainFilter(Connector):
    def __init__(self, name, gain=1):
        super().__init__(name)
        self.gain = gain

        self._add_port("p1", NodeType.ELECTRICAL)
        self.p1._add_node("i", NodeDirection.INPUT)
        self.p1._add_node("o", NodeDirection.OUTPUT)

        self._add_port("p2", NodeType.ELECTRICAL)
        self.p2._add_node("i", NodeDirection.INPUT)
        self.p2._add_node("o", NodeDirection.OUTPUT)

        self._register_node_coupling("P1_P2", self.p1.i, self.p2.o)
        self._register_node_coupling("P2_P1", self.p2.i, self.p1.o)

    def _get_workspace(self, sim):
        if sim.is_audio:
            refill = sim.model.fsig.f.is_changing or any(
                p.is_changing for p in self.parameters
            )
            ws = FilterWorkspace(self, sim, refill)
            ws.set_fill_fn(self.fill)
            ws.frequencies = sim.electrical_frequencies[self.p1.i].frequencies
            return ws
        else:
            return None

    def fill(self, ws):
        for _ in ws.frequencies:
            with ws.sim.component_edge_fill3(
                ws.owner_id, ws.connections.P1_P2_idx, 0, 0, False,
            ) as mat:
                mat[:] = ws.values.gain

            with ws.sim.component_edge_fill3(
                ws.owner_id, ws.connections.P2_P1_idx, 0, 0, False,
            ) as mat:
                mat[:] = ws.values.gain


@model_parameter("gain", 1, 0)
class Filter(Connector):
    def __init__(self, name, gain=1):
        super().__init__(name)
        self.gain = gain

        self._add_port("p1", NodeType.ELECTRICAL)
        self.p1._add_node("i", NodeDirection.INPUT)
        self.p1._add_node("o", NodeDirection.OUTPUT)

        self._add_port("p2", NodeType.ELECTRICAL)
        self.p2._add_node("i", NodeDirection.INPUT)
        self.p2._add_node("o", NodeDirection.OUTPUT)

        self._register_node_coupling("P1_P2", self.p1.i, self.p2.o)
        self._register_node_coupling("P2_P1", self.p2.i, self.p1.o)

    def _get_workspace(self, sim):
        if sim.is_audio:
            refill = sim.model.fsig.f.is_changing or any(
                p.is_changing for p in self.parameters
            )
            ws = FilterWorkspace(self, sim, refill)
            ws.set_fill_fn(self.fill)
            ws.frequencies = sim.electrical_frequencies[self.p1.i].frequencies
            return ws
        else:
            return None

    def fill(self, ws):
        Hz = ws.values.gain * self.eval(ws.sim.model_data.fsig)

        for _ in ws.frequencies:
            with ws.sim.component_edge_fill3(
                ws.owner_id, ws.connections.P1_P2_idx, 0, 0, False,
            ) as mat:
                mat[:] = Hz

            with ws.sim.component_edge_fill3(
                ws.owner_id, ws.connections.P2_P1_idx, 0, 0, False,
            ) as mat:
                mat[:] = Hz


@model_parameter("gain", 1, 0)
class ZPKFilter(Filter):
    def __init__(self, name, z, p, k, *, gain=1):
        super().__init__(name, gain)

        self.z = z
        self.p = p
        self.k = k

    def eval(self, f):
        import scipy.signal as signal

        return signal.freqs_zpk(self.z, self.p, self.k, 2 * np.pi * f)[1]


@model_parameter("gain", 1, 0)
class ButterFilter(ZPKFilter):
    def __init__(self, name, order, btype, frequency, *, gain=1, analog=True):
        import scipy.signal as signal

        zpk = signal.butter(
            order,
            2 * np.pi * np.array(frequency),
            btype=btype,
            analog=analog,
            output="zpk",
        )
        super().__init__(name, *zpk, gain=gain)


@model_parameter("gain", 1, 0)
class Cheby1Filter(ZPKFilter):
    def __init__(self, name, order, rp, btype, frequency, *, gain=1, analog=True):
        import scipy.signal as signal

        zpk = signal.cheby1(
            order,
            rp,
            2 * np.pi * np.array(frequency),
            btype=btype,
            analog=analog,
            output="zpk",
        )
        super().__init__(name, *zpk, gain=gain)
