"""Wire-type objects representing electrical connections between components."""

import logging

import numpy as np

from .general import Connector, borrows_nodes
from .node import NodeType, NodeDirection, SignalNode  # , Port
from .workspace import ConnectorWorkspace
from ..env import warn
from ..parameter import float_parameter

# from ..exceptions import FinesseException


LOGGER = logging.getLogger(__name__)


class WireWorkspace(ConnectorWorkspace):
    pass


@float_parameter("delay", "Delay", validate="_check_delay", units="s")
@borrows_nodes()
class Wire(Connector):
    """A wire represents a flow of information between signal nodes. It can connect two
    specific signal nodes or it can connect two signal ports together. Signal nodes have
    a direction associated with them: input, output, or bidirectional. Depending on what
    direction each node has depends on what the wire will setup when it is connected.
    The rules for node-to-node connections are:

    - input and output: a connection will be formed from the input to the output
      node
    - input to input or output to output: is not allowed.
    - input to bidirectional: a connection will be made from the input node into
      the bidirectional node
    - output to bidirectional: a connection will be made from the bidirectional
      node into the output node
    - bidirectional to bidirectional: two connections will be made that lets
      information flow in both directions between the two nodes.

    When connecting ports the wire will look at the name of each node in the port
    and connect nodes with the same name

    Parameters
    ----------
    name : str, optional
        Name of newly created wire.

    portA, portB : :class:`.Port`, optional
        Ports to connect.

    delay : float, optional
        A delay time for the signal to flow from A to B in seconds
    """

    def __init__(self, name=None, portA=None, portB=None, delay=0):
        given_name = name
        if (portA is None) != (portB is None):
            warn(
                "Cannot construct a wire with only one port connected; ignoring ports."
            )
            portA = None
            portB = None

        if portA is not None and portA.type not in (
            NodeType.ELECTRICAL,
            NodeType.MECHANICAL,
        ):
            raise RuntimeError(
                f"{portA!r} is not an electrical or mechanical port or node"
            )
        if portB is not None and portB.type not in (
            NodeType.ELECTRICAL,
            NodeType.MECHANICAL,
        ):
            raise RuntimeError(
                f"{portB!r} is not an electrical or mechanical port or node"
            )

        if name is None:
            if portA is not None and portB is not None:
                compA = portA.component.name
                compB = portB.component.name
                name = f"{compA}_{portA.name}__{compB}_{portB.name}"
            else:
                raise ValueError(
                    "Cannot create an unconnected wire without " "providing a name"
                )

        super().__init__(name)
        self.delay = delay
        if given_name is None:
            self._namespace = (".wires",)
        else:
            # Also put into main namespace if it has a specific name
            self._namespace = (".", ".wires")

        self.__portA = portA
        self.__portB = portB

        if portA is not None and portB is not None:
            self.connect(portA, portB)

    @property
    def portA(self):
        return self.__portA

    @property
    def portB(self):
        return self.__portB

    def _check_delay(self, value):
        if value < 0:
            raise ValueError("Delay of a wire must not be negative.")

        return value

    def __connect_node_to_node(self, nodeA, nodeB):
        if nodeA.direction == nodeB.direction == NodeDirection.BIDIRECTIONAL:
            p1 = self._add_port("p1", nodeA.type)
            p1._add_node("n1", None, nodeA)
            p2 = self._add_port("p2", nodeB.type)
            p2._add_node("n2", None, nodeB)
            # self._register_node_coupling("P1_P2", n1, n2)
            # self._register_node_coupling("P2_P1", n2, n1)

    def connect(self, A, B):
        """Sets the ports of this `Wire`.

        Parameters
        ----------
        A : :class:`.Port`, optional
            Port to connect

        B : :class:`.Port`, optional
            Port to connect
        """
        if isinstance(A, SignalNode) and isinstance(B, SignalNode):
            self.__connect_node_to_node(A, B)
        else:
            raise NotImplementedError()

        # elif isinstance(A, Port):
        #     if len(A.nodes) == 1:
        #         nodeA = A.nodes[0]
        #     else:
        #         nodeA = A.get_unique_node(lambda node: not node.is_input)

        # if isinstance(portB, SignalNode):
        #     nodeB = portB
        # elif isinstance(portB, Port):
        #     if len(portB.nodes) == 1:
        #         nodeB = portB.nodes[0]
        #     else:
        #         nodeB = portB.get_unique_node(lambda node: node.is_input)

        # if (
        #     nodeA.direction == nodeB.direction
        #     and nodeB.direction != NodeDirection.BIDIRECTIONAL
        # ):
        #     raise Exception(
        #         f"Can not connect two `{nodeA.direction}` nodes ({nodeA!r} -> {nodeB!r})"
        #     )

        # self._add_port("p1", NodeType.ELECTRICAL)
        # self._add_port("p2", NodeType.ELECTRICAL)

        # # From the Wire's perspective the input and output
        # # nodes are swapped around for its ports
        # if nodeA.direction == NodeDirection.INPUT:
        #     self.p1._add_node("i", None, nodeB)
        #     self.p2._add_node("o", None, nodeA)
        # else:
        #     self.p1._add_node("i", None, nodeA)
        #     self.p2._add_node("o", None, nodeB)

        # self._register_node_coupling("P1i_P2o", self.p1.i, self.p2.o)

    def _get_workspace(self, sim):
        if sim.signal:
            self._eval_parameters()
            # Most wires are zero delay, so don't bother refilling them all the time
            refill = (
                (sim.model.fsig.f.is_changing or sim.signal.any_frequencies_changing)
                and self.delay.is_changing
                and self.delay != 0
            )
            ws = WireWorkspace(self, sim)
            ws.signal.add_fill_function(self.fill, refill)
            ws.N_connections = len(self._registered_connections)
            return ws
        else:
            return None

    def fill(self, ws):
        delay = np.exp(-1j * ws.values.delay * ws.sim.model_settings.fsig)
        for i in range(ws.N_connections):
            key = (ws.owner_id, i, 0, 0)
            if key in ws.sim.signal._submatrices:
                ws.sim.signal._submatrices[key][:] = delay
