"""
Top-level objects which specific optical, and otherwise, components
should inherit from.
"""

from copy import copy
from collections import OrderedDict
import enum
import numbers

import numpy as np

from finesse.components.node import NodeType, Port
from finesse.components.modal.variable import VariableWorkspace
from finesse.symbols import Symbol
from finesse.exceptions import (
    ComponentNotConnected,
    NodeException,
    TotalReflectionError,
)
from finesse.parameter import model_parameter, Rebuild
from finesse.utilities import check_name
from finesse.element import ModelElement


def borrows_nodes():
    def func(cls):
        cls._borrows_nodes = True
        return cls

    return func


@enum.unique
class CouplingType(enum.Enum):
    """An enum describing the type of coupling
    between two nodes.
    """

    OPTICAL_TO_OPTICAL = 0
    OPTICAL_TO_ELECTRICAL = 1
    OPTICAL_TO_MECHANICAL = 2
    ELECTRICAL_TO_ELECTRICAL = 3
    ELECTRICAL_TO_OPTICAL = 4
    ELETRICAL_TO_MECHANICAL = 5
    MECHANICAL_TO_MECHANICAL = 6
    MECHANICAL_TO_OPTICAL = 7
    MECHANICAL_TO_ELECTRICAL = 8


def determine_coupling_type(from_node, to_node):
    """Retrieves the type of coupling (see :class:`.CouplingType`)
    between two nodes.

    Parameters
    ----------
    from_node : :class:`.Node`
        Node which couples into `to_node`.

    to_node : :class:`.Node`
        Node which has a coupling from `from_node`.

    Returns
    -------
    coupling_t : :class:`.CouplingType`
        The type of coupling between the two given nodes.
    """
    convert = {
        (NodeType.OPTICAL, NodeType.OPTICAL): CouplingType.OPTICAL_TO_OPTICAL,
        (NodeType.OPTICAL, NodeType.ELECTRICAL): CouplingType.OPTICAL_TO_ELECTRICAL,
        (NodeType.OPTICAL, NodeType.MECHANICAL): CouplingType.OPTICAL_TO_MECHANICAL,
        (
            NodeType.ELECTRICAL,
            NodeType.ELECTRICAL,
        ): CouplingType.ELECTRICAL_TO_ELECTRICAL,
        (NodeType.ELECTRICAL, NodeType.OPTICAL): CouplingType.ELECTRICAL_TO_OPTICAL,
        (
            NodeType.ELECTRICAL,
            NodeType.MECHANICAL,
        ): CouplingType.ELETRICAL_TO_MECHANICAL,
        (
            NodeType.MECHANICAL,
            NodeType.MECHANICAL,
        ): CouplingType.MECHANICAL_TO_MECHANICAL,
        (NodeType.MECHANICAL, NodeType.OPTICAL): CouplingType.MECHANICAL_TO_OPTICAL,
        (
            NodeType.MECHANICAL,
            NodeType.ELECTRICAL,
        ): CouplingType.MECHANICAL_TO_ELECTRICAL,
    }
    return convert[(from_node.type, to_node.type)]


@enum.unique
class InteractionType(enum.Enum):
    """An enum describing the type of interaction
    between two nodes.
    """

    REFLECTION = 0
    TRANSMISSION = 1


class FrequencyGenerator:
    """
    The base class for components which generate optical frequencies.

    A component inheriting from this class will allow the model to query
    the component to ask what frequencies it wants to use. Frequency generation
    comes in the form of either a laser or something that modulates.
    """

    def _couples_frequency(self, ws, connection, frequency_in, frequency_out):
        """
        This method returns whether this element is coupling frequencies for
        a particular connection.

        For example, a modulator would modulator frequencies when a field
        passes through it. Or a suspended mirror would couple the upper and
        lower sidebands on reflection due to radiation pressure effects.

        Parameters
        ----------
        ws : :class:`.ElementWorkspace`
            Workspace for this particular component
        connection : str
            Name of the connection being queried
        frequency_in : :class:`.Frequency`
            Input frequency
        frequency_out : :class:`.Frequency`
            Output frequency

        Returns
        -------
        bool
            True if frequencies couple at this element
        """
        return False

    def _modulation_frequencies(self):
        return []

    def _source_frequencies(self):
        return []

    def _on_response(self, freqWeakRef):
        """
        Callback function that model calls to say whether requested
        frequency was granted or not. If so a weak reference to the
        frequency object is returned.

        Parameters
        ----------
        freqWeakRef: Weakref.ref
            Weak reference to the assigned Frequency object

        Raises
        ------
        Exception
            If passed a name to a frequency this element did not
            ask for originally.
        """
        # if freqWeakRef() in self.__requested_frequencies:
        self.__frequencies.append(freqWeakRef)
        # else:
        #    raise Exception(f"{self} never requested a frequency {freqWeakRef()}")


class Connector(ModelElement):
    """Base class for any component which connects nodes together.

    Internally it stores the nodes and the connections associated with the component. During the
    matrix build this class will then ensure that the matrix elements for each coupling requested
    are allocated and and the required matrix view for editing their values is retrieved.

    The inheriting class should call ``_register_node`` and ``_register_coupling`` to define the
    connections it wants to use.

    Parameters
    ----------
    name : str
        Name of the new `Connector` instance.
    """

    _borrows_nodes = False

    def __init__(self, name, connections_type=None):
        from finesse.components.workspace import Connections

        super().__init__(name)

        self.__connections_type = connections_type or Connections
        self.__connections = OrderedDict()
        self.__ports = OrderedDict()
        self.__interaction_types = {}
        # ABCD matrices dict stores {
        #   (from_node, to_node, direction):
        #   M_symbolic, M_numeric, cached_M_symbolic, changing_elements
        # }
        self._abcd_matrices = {}

        self.knm_logging = set()  # set of "Knm" strings representing matrices to log

    def __repr__(self):
        return "<'{}' @ {} ({})>".format(
            self.name, hex(id(self)), self.__class__.__name__
        )

    def __nodes_of(self, node_type):
        return tuple([node for node in self.nodes.values() if node.type == node_type])

    @property
    def connections_type(self):
        return self.__connections_type

    @property
    def optical_nodes(self):
        """The optical nodes stored by the connector.

        :getter: Returns a list of the stored optical nodes (read-only).
        """
        return self.__nodes_of(NodeType.OPTICAL)

    @property
    def mechanical_nodes(self):
        """The mechanical nodes stored by the connector.

        :getter: Returns a list of the stored mechanical nodes (read-only).
        """
        return self.__nodes_of(NodeType.MECHANICAL)

    @property
    def electrical_nodes(self):
        """The electrical nodes stored by the connector.

        :getter: Returns a list of the stored electric nodes (read-only).
        """
        return self.__nodes_of(NodeType.ELECTRICAL)

    @property
    def ports(self):
        """
        Retrieves the ports available at the object.

        Returns
        -------
        tuple
            Read-only tuple of the ports available at this object.
        """
        return tuple(self.__ports.values())

    def _add_port(self, name, type):
        """
        Creates either an electrical, mechanical, or optical port for this component.
        Each port can then have multiple different nodes associated with - each node
        being an equation to solve for in the linear system.

        For example, the input and output optical field at one part of a component
        would be one port, i.e. reflection from one side of a mirror.

        The port is added to the component object directly to be referenced at a later
        time when the users is connecting components or definining couplings in a component.
        """
        check_name(name)

        if name in self.ports:
            raise Exception("Port %s already exists for this object" % name)

        if hasattr(self, name):
            raise Exception(
                "Port name %s already exists as an attribute in of this object" % name
            )

        p = Port(name, self, type)
        self.__ports[name] = p

        # self._unfreeze()
        assert not hasattr(self, name)
        setattr(self, name, p)
        # self._freeze()

    @property
    def _registered_connections(self):
        return copy(self.__connections)

    def coupling_type(self, from_node, to_node):
        """Obtains the type of coupling (see :class:`.CouplingType`)
        between the two specified nodes at this component.

        Parameters
        ----------
        from_node : :class:`.Node`
            Node which has a forwards coupling to `to_node`.

        to_node : :class:`.Node`
            Node which has a backwards coupling from `from_node`.

        Returns
        -------
        coupling_t : :class:`.CouplingType`
            The type of coupling between the specified nodes.
        """
        try:
            return determine_coupling_type(from_node, to_node)
        except KeyError:
            return None

    def interaction_type(self, from_node, to_node):
        """Obtains the type of interaction (see :class:`.InteractionType`)
        between the two specified nodes at this component.

        Parameters
        ----------
        from_node : :class:`.Node`
            Node which has a forwards coupling to `to_node`.

        to_node : :class:`.Node`
            Node which has a backwards coupling from `from_node`.

        Returns
        -------
        interaction_t : :class:`.InteractionType`
            The type of interaction between the specified nodes.
        """
        try:
            return self.__interaction_types[(from_node.full_name, to_node.full_name)]
        except KeyError:
            return None

    @property
    def nodes(self):
        """
        All the nodes of all the ports at this component. Order is likely to
        be the order in which the ports and nodes were created, but this is not
        guaranteed.

        Returns
        -------
        nodes : tuple(:class:`.Node`)
        """
        nodes = []

        for port in self.__ports.values():
            nodes.extend(port.nodes)

        return {n.full_name: n for n in nodes}

    def _register_node_coupling(
        self,
        connection_id: int,
        from_node,
        to_node,
        interaction_type=None,
        forced_name=None,
    ):
        """
        Registers that this element will connect the output of
        one of its nodes to the input of another.

        Each element is responsible for requesting connections
        to be made within a Model. In practice this means the
        model will allocate the required matrix elements for
        this element to fill in.

        Once the model knows which connections the element
        will want, when it builds the matrix it will provide
        this element with a SubMatrixView. For example:

            self._register_node_coupling(self.n1.i, self.n1.o)

        this will take the input of node n1 and connect it to
        the output of node n1. For a Mirror component, this would be a
        reflection.

        Parameters
        ----------
        connection_id : int
            Integer ID for this connection. Must be unique for this element

        from_node : :class:`.Node`
            The input node

        to_node : :class:`.Node`
            The output node

        interaction_type : :class:`.InteractionType`, optional
            The type of interaction between the nodes if applicable.

        forced_name : str, optional
            Can force the name of a connection. Used by spaces/wires/joints for
            using the correct name as it doesn't own the node
        """
        from finesse.components import Space, Wire

        if forced_name is None:
            name = "{}->{}".format(from_node.full_name, to_node.full_name)
        else:
            name = forced_name

        try:
            if self._model is not None:
                raise Exception("Component has already been added to a model")
        except ComponentNotConnected:
            pass

        if name in self.__connections:
            raise Exception(
                "Connection called {} already set at component {}".format(
                    self.name, name
                )
            )

        # TODO: decide whether we actually need this - shouldn't be possible
        #       to connect non-existing ports without python complaining about
        #       an undefined parameter first anyway
        if isinstance(self, Space) or isinstance(self, Wire):
            if from_node.port not in from_node.port.component.ports:
                raise Exception()
            if to_node.port not in to_node.port.component.ports:
                raise Exception()
        else:
            if from_node.full_name not in self.nodes:
                raise Exception(
                    "Node {}.{} is not available at component `{}`".format(
                        from_node.port.name, from_node.name, self.name
                    )
                )
            if to_node.full_name not in self.nodes:
                raise Exception(
                    "Node {}.{} is not available at component `{}`".format(
                        to_node.port.name, to_node.name, self.name
                    )
                )
        if (from_node.full_name, to_node.full_name) in self.__connections.values():
            raise Exception(
                f"Connection between {(from_node.full_name, to_node.full_name)} already exists"
            )

        self.__connections[connection_id] = (from_node.full_name, to_node.full_name)

        if interaction_type is not None:
            self.__interaction_types[
                (from_node.full_name, to_node.full_name)
            ] = interaction_type

    def _clear_sim_abcd_cache(self):
        self._abcd_matrices = {
            k: (M_sym, M_num, None, np.ones((2, 2), dtype=np.intc))
            for k, (M_sym, M_num, _, __) in self._abcd_matrices.items()
        }

    def _ABCD_prechecks(self, from_node, to_node):
        """Performs common checks on `from_node` and `to_node`
        before allowing an ABCD matrix computation to proceed.

        Checks that `from_node` and `to_node` are contained within
        the associated components' ``nodes.values()`` attribute. Also
        checks that `from_node` and `to_node` are not both inputs or
        both outputs.

        Parameters
        ----------
        from_node : :class:`.OpticalNode`
            Node to trace from.

        to_node : :class:`.OpticalNode`
            Node to trace to.

        Raises
        ------
        err : :class:`.NodeException`
            If either `from_node` or `to_node` are not in ``self.nodes``
            or if `from_node` and `to_node` are both inputs or both outputs.
        """
        if from_node not in self.nodes.values():
            raise NodeException(
                "Node {} is not associated with component {}".format(from_node, self),
                from_node,
            )

        if to_node not in self.nodes.values():
            raise NodeException(
                "Node {} is not associated with component {}".format(to_node, self),
                to_node,
            )

        if from_node.is_input and to_node.is_input:
            raise NodeException(
                "Cannot compute ABCD matrix when from_node"
                "and to_node are both input nodes.",
                [from_node, to_node],
            )

        if not from_node.is_input and not to_node.is_input:
            raise NodeException(
                "Cannot compute ABCD matrix when from_node"
                "and to_node are both output nodes.",
                [from_node, to_node],
            )

        if not from_node.is_neighbour(to_node):
            raise NodeException(
                f"No coupling exists between {from_node} -> {to_node}",
                [from_node, to_node],
            )

    def ABCD(
        self,
        from_node,
        to_node,
        direction="x",
        symbolic=False,
        retboth=False,
        _sim_cache=False,
    ):
        """ABCD matrix computation for a generic component.

        Parameters
        ----------
        from_node : :class:`.OpticalNode` or :class:`.Port` or int
            Node to trace from. If a port is given then the
            input optical node of the port is used by default.

            If an integer, x, is given then from_node will be determined
            as ``m.p<x>.i`` where ``m`` is the mirror instance.

        to_node : :class:`.OpticalNode` or :class:`.Port` or int
            Node to trace to. If a port is given then the
            output optical node of the port is used by default.

            If an integer, y, is given then from_node will be determined
            as ``m.p<y>.o`` where ``m`` is the mirror instance.

        direction : str
            Direction of ABCD matrix computation, default is 'x'. Note the
            ABCD matrix returned is dimension-independent in the generic case,
            thus this method will return the same result for both 'x' and 'y'.

        Returns
        -------
        out : :class:`numpy.ndarray`
            The ABCD matrix for the specified coupling and plane.

        Raises
        ------
        err : :class:`.NodeException`
            If either `from_node` or `to_node` are not in ``self.nodes``
            or if `from_node` and `to_node` are both inputs or both outputs.
        """
        if isinstance(from_node, numbers.Integral):
            from_node = getattr(self, f"p{from_node}")
        if isinstance(to_node, numbers.Integral):
            to_node = getattr(self, f"p{to_node}")

        if isinstance(from_node, Port):
            from_node = from_node.i
        if isinstance(to_node, Port):
            to_node = to_node.o

        M_sym, M_num, _, __ = self._abcd_matrices.get(
            (from_node, to_node, direction), (None, None, None, None)
        )

        if M_sym is None:
            if isinstance(M_num, TotalReflectionError):
                raise M_num

            self._ABCD_prechecks(from_node, to_node)
            if retboth:
                return np.eye(2, dtype=object), np.eye(2)

            return np.eye(2)

        # Make an optimised symbolic ABCD containing only changing symbols
        # for a simulation -> this cached matrix will then be used for evaluations
        if _sim_cache:
            cached_M_sym = np.array(M_sym)
            is_changing = np.zeros((2, 2), dtype=np.intc)
            for i in range(2):
                for j in range(2):
                    if isinstance(cached_M_sym[i][j], Symbol):
                        cached_M_sym[i][j] = cached_M_sym[i][j].eval(
                            keep_changing_symbols=True
                        )
                        is_changing[i][j] = isinstance(cached_M_sym[i][j], Symbol)

            self._abcd_matrices[(from_node, to_node, direction)] = (
                M_sym,
                M_num,
                cached_M_sym,
                is_changing,
            )

        if retboth:
            return M_sym, M_num

        if symbolic:
            return M_sym

        return M_num


@model_parameter("value", "Value", 1, Rebuild.NA, is_default=True)
class Variable(ModelElement):
    def __init__(self, name, value):
        super().__init__(name)
        self.value = value

    def __repr__(self):
        return "<'{}' @ {} ({})>".format(
            self.name, hex(id(self)), self.__class__.__name__
        )

    def _get_workspace(self, sim):
        return VariableWorkspace(self)
