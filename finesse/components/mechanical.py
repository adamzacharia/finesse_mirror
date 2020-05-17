import numpy as np
import logging

from finesse.components import Connector, NodeType, NodeDirection
from finesse.element import model_parameter
from finesse.components.matrixfill import ConnectorWorkspace

LOGGER = logging.getLogger(__name__)


class Joint(Connector):
    """Represents a mechanical joint between two mechanical ports in the model.

    TODO:
        - Need some way of specifying transfer functions for coupling
          between the two ports in question.

    Parameters
    ----------
    name : str, optional
        Name of newly created joint.

    portA, portB : :class:`.Port`, optional
        Ports to connect.

    connections : ?
    """

    def __init__(self, name=None, portA=None, portB=None, connections=None):
        if (portA is None) != (portB is None):
            LOGGER.warn(
                "Can't construct a joint with only one port "
                "connected, ignoring ports."
            )
            portA = None
            portB = None

        if portA is not None and portA.type != NodeType.MECHANICAL:
            raise Exception("PortA argument is not a mechanical port")
        if portB is not None and portB.type != NodeType.MECHANICAL:
            raise Exception("PortB argument is not a mechanical port")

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
        self._add_to_model_namespace = False

        self.portA = portA
        self.portB = portB

        """
        The mechanical ports have nodes that are the motion degrees of
        freedom, so there can potentially be many, but the usual are z,
        yaw, pitch. We just make copies of the nodes here that are in
        each mechanical port.
        """
        self._add_port("n1", NodeType.MECHANICAL)
        self._add_port("n2", NodeType.MECHANICAL)

        if portA is not None and portB is not None:
            self.connect(portA, portB)

    def connect(self, portA, portB):
        """
        Sets the ports of this `Joint`.

        Parameters
        ----------
        portA : :class:`.Port`, optional
            Port to connect

        portB : :class:`.Port`, optional
            Port to connect
        """
        for n in portA.nodes:
            self.n1._add_node(n.name, None, n)

        for n in portB.nodes:
            self.n2._add_node(n.name, None, n)
        """
        I'm not sure of the perfect way to link up two mechanical ports.
        For now I'm going to link up matching names. So z motion of one
        mech port is linked to the z node of the other.

        If there is only one node in a port in both then just connect
        them up.
        """
        if len(portA.nodes) == len(portB.nodes) == 1:
            self._register_node_coupling(portA.nodes[0], portB.nodes[0])
        else:
            for na in portA.nodes:
                for nb in portB.nodes:
                    if na.name == nb.name:
                        self._register_node_coupling(na, nb)

    def _on_init(self, sim):
        # TODO: (sjr) does this need to have rows > 1 for HOM simulations?
        self.__I = np.eye(sim.nhoms, dtype=np.complex128)

    def _fill_matrix(self, sim):
        if not sim.is_audio:
            return
        for c in list(self._registered_connections):
            with sim.component_edge_fill(self, c, None, None) as mat:
                mat[:] = self.__I


class PZT(Connector):
    def __init__(self, name):

        super().__init__(name)

        self._add_port("pzt", NodeType.ELECTRICAL)
        self.pzt._add_node("i", NodeDirection.INPUT)

        self._add_port("mech", NodeType.MECHANICAL)
        self.mech._add_node("z")

        self._register_node_coupling(self.pzt.i, self.mech.z)

    def _fill_matrix(self, sim):
        if sim.is_audio:
            for freq in sim.frequencies:
                with sim.component_edge_fill(self, "pzt.i->mech.z", freq, None) as mat:
                    mat[:] = self.__I


class FreeMassWorkspace(ConnectorWorkspace):
    pass


@model_parameter("mass", 1, 0, "kg")
@model_parameter("I_pitch", 1, 0, "kg·m^2")
@model_parameter("I_yaw", 1, 0, "kg·m^2")
class FreeMass(Connector):
    """Simple free mass suspension of an object.

    The object being suspended must have a mechanical port with
    nodes z, pitch, and yaw and forces F_z, F_pitch, and F_yaw.
    """

    def __init__(self, name, mech_port, mass=1, I_yaw=1, I_pitch=1):
        super().__init__(name)
        self.mass = mass
        self.I_yaw = I_yaw
        self.I_pitch = I_pitch
        # Add motion and force nodes to mech port.
        # Here we duplicate the already created mechanical
        # nodes in some other connector element
        self._add_port("mech", NodeType.MECHANICAL)
        self.mech._add_node("z", None, mech_port.z)
        self.mech._add_node("yaw", None, mech_port.yaw)
        self.mech._add_node("pitch", None, mech_port.pitch)
        self.mech._add_node("F_z", None, mech_port.F_z)
        self.mech._add_node("F_yaw", None, mech_port.F_yaw)
        self.mech._add_node("F_pitch", None, mech_port.F_pitch)
        # We just have direct coupling between DOF, no cross-couplings
        self._register_node_coupling("F_2_Z", self.mech.F_z, self.mech.z)
        self._register_node_coupling("F_2_YAW", self.mech.F_yaw, self.mech.yaw)
        self._register_node_coupling("F_2_PITCH", self.mech.F_pitch, self.mech.pitch)

    def _get_workspace(self, sim):
        if sim.is_audio:
            refill = (
                self.mass.is_changing
                | self.I_pitch.is_changing
                | self.I_yaw.is_changing
            )
            ws = FreeMassWorkspace(self, sim, refill)
            ws.set_fill_fn(self.fill)
            return ws
        else:
            return None

    def fill(self, ws):
        f = ws.sim.model_data.fsig
        Hz = -1 / (self.mass.value * f ** 2)
        with ws.sim.component_edge_fill3(
            ws.owner_id, ws.connections.F_2_Z_idx, None, None, False,
        ) as mat:
            mat[:] = Hz
