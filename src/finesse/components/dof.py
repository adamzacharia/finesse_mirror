from finesse.components.node import NodeType, NodeDirection, Node
from finesse.components.general import Connector, ModelElement
from finesse.components.workspace import ConnectorWorkspace, Connections, ConnectionSetting
import numpy as np
from finesse.parameter import model_parameter, Rebuild


class DOFWorkspace(ConnectorWorkspace):
    def __init__(self, owner, sim, refill):
        super().__init__(owner, sim, refill, refill, Connections(), Connections())
        self.drives = None
        self.amplitudes = None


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

        self._add_port("AC", NodeType.ELECTRICAL)
        self.AC._add_node("i", NodeDirection.INPUT)
        self._add_port("out", node.type)

        for i, node in enumerate(self.drives):
            self.out._add_node(f"o{i}", None, node=self.drives[i])
            self._register_node_coupling(f"AC_out{i}", self.AC.i, self.drives[i])
        
        try:
            for node, amp in zip(self.drives, self.amplitudes):
                dc_param = node.dc_parameter
                if dc_param is None:
                    raise Exception(f"Node {node} does not have an associated DC parameter")
                # Here we set the DC parameter associated with a node to track the
                # value of the DC parameter of this DOF.
                # mark that this element will be controlling the value of this parameter
                node.dc_parameter.set_external_setter(self, amp * self.DC.ref)

            self.DC = DC
        except AttributeError:
            pass

    
    @property
    def node(self):
        ":getter: Returns the node to be used for driving."
        return self.p1.i

    @property
    def drives(self):
        ":getter: Returns The nodes this degree of freedom drives."
        return tuple(self.__nodes)

    @property
    def amplitudes(self):
        ":getter: Returns the node amplitudes which a node is driven."
        return tuple(self.__amplitudes)

    @property
    def dc_enabled(self):
        """:getter: Returns True if all driving nodes have an associated DC parameter that can be varied."""
        return all((_.dc_parameter is not None for _ in self.drives))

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
        for idx in range(len(ws.drives)):
            # Need to loop and determine if our connections have
            # been allocated or not
            mat_views = getattr(ws.signal.connections, "AC_out"+str(idx))
            if mat_views:
                # All connections are just their amplitude value
                # assumes no HOM couplings or anything between elec
                # and mechanical nodes
                try:
                    mat_views[0][:] = ws.amplitudes[idx]
                except:
                    breakpoint()
            

class Readout(ModelElement):
    def __init__(self, name, node):
        super().__init__(name)
        self.__node = node
        self._add_to_model_namespace = True
        self._namespace = ".readouts"

    @property
    def node(self):
        return self.__node
