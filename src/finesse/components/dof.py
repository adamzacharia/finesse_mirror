from finesse.components.node import NodeType, NodeDirection, Node
from finesse.components.general import Connector, ModelElement
from finesse.components.workspace import ConnectorWorkspace, Connections
import numpy as np
from finesse.parameter import model_parameter, Rebuild
from finesse.utilities.misc import calltracker

class DOFWorkspace(ConnectorWorkspace):
    def __init__(self, owner, sim, refill):
        super().__init__(owner, sim, refill, refill, Connections(), Connections())

@model_parameter(
    "DC", "DC state of degree of freedom", 0, Rebuild.PlaneWave,
)
class DegreeOfFreedom(Connector):
    def __init__(self, name, node, amplitude=1, *node_amp_pairs, DC=0):
        Connector.__init__(self, name)
        self.__nodes = tuple((node, *node_amp_pairs[::2]))
        self.__amplitudes = tuple((amplitude, *node_amp_pairs[1::2]))

        if len(self.drives) != len(self.amplitudes):
            raise Exception(
                f"Nodes and amplitudes were not the same length, {len(self.drives)} vs {len(self.amplitudes)}"
            )

        for node in self.drives:
            if not isinstance(node, Node):
                raise Exception(
                    f"Degree of freedom ({name}) input `{node}` should be a Node"
                )
            if not (node.type == NodeType.ELECTRICAL or node.type == NodeType.MECHANICAL):
                raise Exception(
                    f"Degree of freedom ({name}) input `{node}` should be an electrical or mechanical node"
                )

        for amp in self.amplitudes:
            if not (np.isscalar(amp) and np.real(amp)):
                raise Exception(
                    f"Degree of freedom ({name}) amplitude `{amp}` is not a real number"
                )

        self._add_to_model_namespace = True

        self._add_port("p1", NodeType.ELECTRICAL)
        self.p1._add_node("i", NodeDirection.INPUT)

        self._add_port("p2", node.type)
        for i, node in enumerate(self.drives):
            self.p2._add_node(f"o{i}", None, node=self.drives[i])
            self._register_node_coupling(f"P1_P2{i}", self.p1.i, self.drives[i])

        self.DC = DC

        for node, amp in zip(self.drives, self.amplitudes):
            dc_param = node.dc_parameter
            if dc_param is None:
                raise Exception(f"Node {node} does not have an associated DC parameter")
            # Here we set the DC parameter associated with a node to track the
            # value of the DC parameter of this DOF.
            # mark that this element will be controlling the value of this parameter
            node.dc_parameter.set_external_setter(self, amp * self.DC.ref)

    @property
    def node(self):
        ":getter: Returns the node to be used for driving."
        return self.p1.i

    @property
    def AC(self):
        ":getter: Returns the node to be used for driving."
        return self.p1.i

    def eval(self, omega):
        return 1

    @property
    def drives(self):
        ":getter: Returns The nodes this degree of freedom drives."
        return self.__nodes

    @property
    def amplitudes(self):
        ":getter: Returns the node amplitudes which a node is driven."
        return self.__amplitudes

    def _get_workspace(self, sim):
        if sim.signal:
            ws = DOFWorkspace(self, sim, False)
            ws.signal.set_fill_function(self.__fill)
            ws.drives = self.drives
            ws.amplitudes = self.amplitudes
            return ws
        else:
            return None

    def __fill(self, ws):
        # All connections are just the amplitude
        for idx in range(len(ws.drives)):
            with ws.sim.signal.component_edge_fill3(ws.owner_id, idx, 0, 0,) as mat:
                mat[:] = ws.amplitudes[idx]


class Readout(ModelElement):
    def __init__(self, name, node):
        super().__init__(name)
        self.__node = node
        self._add_to_model_namespace = True
        self._namespace = ".readouts"

    @property
    def node(self):
        return self.__node
