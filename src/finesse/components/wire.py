"""Wire-type objects representing electrical connections between components."""

import logging

import numpy as np

from .general import Connector, borrows_nodes
from .node import NodeType, NodeDirection, SignalNode, Port
from .workspace import ConnectorWorkspace
from ..env import warn
from ..parameter import float_parameter

LOGGER = logging.getLogger(__name__)


class WireWorkspace(ConnectorWorkspace):
    pass


@float_parameter("delay", "Delay", validate="_check_delay", units="s")
@borrows_nodes()
class Wire(Connector):
    """Represents a wire between two electrical components in the interferometer
    configuration.

    Parameters
    ----------
    name : str, optional
        Name of newly created wire.

    portA, portB : :class:`.Port`, optional
        Ports to connect.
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

        self._add_port("p1", NodeType.ELECTRICAL)
        self._add_port("p2", NodeType.ELECTRICAL)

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

    def connect(self, portA, portB):
        """Sets the ports of this `Wire`.

        Parameters
        ----------
        portA : :class:`.Port`, optional
            Port to connect

        portB : :class:`.Port`, optional
            Port to connect
        """
        if isinstance(portA, SignalNode):
            nodeA = portA
        elif isinstance(portA, Port):
            if len(portA.nodes) == 1:
                nodeA = portA.nodes[0]
            else:
                nodeA = portA.get_unique_node(lambda node: not node.is_input)

        if isinstance(portB, SignalNode):
            nodeB = portB
        elif isinstance(portB, Port):
            if len(portB.nodes) == 1:
                nodeB = portB.nodes[0]
            else:
                nodeB = portB.get_unique_node(lambda node: node.is_input)

        if (
            nodeA.direction == nodeB.direction
            and nodeB.direction != NodeDirection.BIDIRECTIONAL
        ):
            raise Exception(
                f"Can not connect two `{nodeA.direction}` nodes ({nodeA!r} -> {nodeB!r})"
            )

        # From the Wire's perspective the input and output
        # nodes are swapped around for its ports
        if nodeA.direction == NodeDirection.INPUT:
            self.p1._add_node("i", None, nodeB)
            self.p2._add_node("o", None, nodeA)
        else:
            self.p1._add_node("i", None, nodeA)
            self.p2._add_node("o", None, nodeB)

        self._register_node_coupling("P1i_P2o", self.p1.i, self.p2.o)

    def _get_workspace(self, sim):
        if sim.signal:
            _, is_changing = self._eval_parameters()
            # Most wires are zero delay, so don't bother refilling them all the time
            refill = (
                (sim.model.fsig.f.is_changing or sim.signal.any_frequencies_changing)
                and self.delay.is_changing
                and self.delay != 0
            )

            ws = WireWorkspace(self, sim)
            ws.frequencies = sim.signal.signal_frequencies[self.p1.i].frequencies
            # Set the fill function for this simulation
            ws.signal.add_fill_function(self.fill, refill)
            return ws
        else:
            return None

    def fill(self, ws):
        for _ in ws.frequencies:
            if ws.signal.connections.P1i_P2o_idx > -1:
                with ws.sim.signal.component_edge_fill3(
                    ws.owner_id,
                    ws.signal.connections.P1i_P2o_idx,
                    _.index,
                    _.index,
                ) as mat:
                    mat[:] = np.exp(1j * ws.values.delay * _.f)
