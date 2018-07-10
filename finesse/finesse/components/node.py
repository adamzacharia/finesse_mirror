"""
Objects for connecting and registering connections between components.
"""

import enum
import weakref

from finesse.freeze import canFreeze, Freezable
from finesse.gaussian import BeamParam
from finesse.utilities import check_name

class QSetMode(enum.Enum):
    """
    Enum describing how the q (beam-parameter) value
    of a :class:`.Node` instance has been set.
    """
    USER = 0
    AUTO = 1


class NodeType(enum.Enum):
    """
    Enum describing the physical connection type of a :class:`.Node`
    """
    OPTICAL = 0
    ELECTRICAL = 1
    MECHANICAL = 2


class Nodes(Freezable):
    """
    A wrapper around a dictionary containing the nodes at
    a component.
    """
    def __init__(self):
        """Constructs a new, empty instance of `Nodes`."""
        self.__nodes = {}

    def __contains__(self, key):
        return key in self.__nodes

    def __getitem__(self, key):
        return self.__nodes[key]

    def __setitem__(self, key, value):
        self.__nodes[key] = value
        self._unfreeze()
        setattr(self, key, value)
        self._freeze()

    def __len__(self):
        return len(self.__nodes)

    def __iter__(self):
        return iter(self.__nodes.values())

    def values(self):
        """Retrieves a list of all the :class:`.Node` instances
        stored within this object.
        """
        return self.__nodes.values()


class Node(object):
    """
    An object representation of a specific connection at a component. Mathematically
    a node represents a single equation in the interferometer matrix.

    A `Node` represents a connection point of a component and can only
    be owned by a single component instance - with weak references stored
    by the connected components.
    """
    def __init__(self, name, component, node_type):
        """Constructs a new instance of `Node` with the specified properties.

        Parameters
        ----------
        name : str
            Name of this node

        component : Sub-class of :class:`finesse.components.general.Connector`
            The component that this node belongs to

        node_type : :class:`.NodeType`
            Physical node type
        """
        self.__component = weakref.ref(component)
        self.__name = check_name(name)
        self.__type = node_type

    def __repr__(self):
        return "<Node {}.{}>".format(self.component.name, self.name)

    @property
    def type(self):
        """:class:`.NodeType` of the node object.

        :getter: Returns the node-type of the node (read-only).
        """
        return self.__type

    @property
    def name(self):
        """Name of the node object.

        :getter: Returns the name of the node (read-only).
        """
        return self.__name

    @property
    def _model(self): return self.__component()._model

    @property
    def component(self):
        """The component which has ownership of this node.

        :getter: Returns the component that this node belongs to (read-only).
        """
        return self.__component()

    @property
    def attached_space(self):
        """A reference to the :class:`.Space`
        object attached to this node.

        :getter: Returns a reference to the :class:`.Space`
                 object attached to the node (read-only).
        """
        if self.__is_input:
            edges = self._model.network.in_edges(self)
        else:
            edges = self._model.network.out_edges(self)

        if not edges: return None

        _edges = list(edges)
        edge_data = self._model.network.get_edge_data(*(_edges[0]))

        return edge_data['owner']()


class MechanicalNode(Node):
    """
    An object representation of a specific mechanical degree of freedom of a
    component.
    """
    def __init__(self, name, component):
        """Constructs a new instance of `MechanicalNode` with the specified properties.

        Parameters
        ----------
        name : str
            Name of the mechanical motion

        component : Sub-class of :class:`finesse.components.general.Connector`
            The component that this node belongs to
        """
        super().__init__(name, component, NodeType.MECHANICAL)

    def __repr__(self):
        return "<MechanicalNode {}.{}>".format(self.component.name, self.name)


class OpticalNode(Node):
    """
    An object representation of a specific optical port connection at a component.
    OpticalNodes also have additional physical
    properties such as the beam parameter (of type :class:`.BeamParam`)
    at the nodes' position within the interferometer.
    """
    def __init__(self, component, port, is_input):
        """Constructs a new instance of `OpticalNode` with the specified properties.

        Parameters
        ----------
        component : Sub-class of :class:`finesse.components.general.Connector`
            The component that this node belongs to

        port : int
            Optical port number, port > 0

        is_input : bool
            True if the field at this node is going into the component
        """

        assert(port > 0)
        self.__port = int(port)
        self.__is_input = is_input

        name = "n%i" % self.port

        if is_input:
            name += 'i'
        else:
            name += 'o'

        super().__init__(name, component, NodeType.OPTICAL)


        self.__qx = (None, None)
        self.__qy = (None, None)


    def __repr__(self):
        return "<OpticalNode {}.{}>".format(self.component.name, self.name)

    @property
    def port(self):
        """Port number of the node defining the connection point
        on the owning component.

        :getter: Returns the node's port number.
        """
        return self.__port

    @property
    def is_input(self):
        """Flag indicating whether this node is an input to
        the associated component.

        :getter: Returns `True` if the field at this node
                 goes into `self.component` (read-only).
        """
        return self.__is_input

    def __q_set_check(self, value):
        if isinstance(value, complex):
            return BeamParam(q=value)
        if isinstance(value, BeamParam):
            return value
        raise TypeError(
            "The type of qx must be either "
            "finesse.gaussian.BeamParam or complex."
        )

    @property
    def q_mode(self):
        """The set-mode(s) of the nodes' `q` value.

        :getter: Returns the `q` set-mode (read-only). If the set-modes
                 for the tangential and sagittal planes are different then it
                 returns a tuple of the modes for each of these parameters.
        """
        if self.__qx[1] == self.__qy[1]:
            return self.__qx[1]
        return (self.__qx[1], self.__qy[1])

    @property
    def q(self):
        """Beam parameter value at this node.

        :getter: Returns the beam parameter at this node. If the beam
                 parameters in the tangential and sagittal planes are
                 different then it returns a tuple of the two parameters.
        :setter: Sets the beam parameter at this node. If the argument
                 provided is a 2-tuple then the parameter is set astigmatically
                 for the node.
        """
        if self.qx is None:
            return None
        if self.qx.q == self.qy.q:
            return self.qx
        return (self.qx, self.qy)

    @q.setter
    def q(self, value):
        if hasattr(value, '__getitem__'): # both qx and qy specified
            try:
                self.qx = value[0]
                self.qy = value[1]
            except TypeError: raise
        else: # only one q specified
            try:
                self.qx = value
                self.qy = value
            except TypeError: raise

    @property
    def qx_mode(self):
        """The set-mode of the nodes' `qx` value.

        :getter: Returns the `qx` set-mode (read-only), the
                 type of the return value is :class:`.QSetMode`.
        """
        return self.__qx[1]

    @property
    def qy_mode(self):
        """The set-mode of the nodes' `qy` value.

        :getter: Returns the `qy` set-mode (read-only), the
                 type of the return value is :class:`.QSetMode`.
        """
        return self.__qy[1]

    @property
    def qx(self):
        """Beam parameter value in the tangential plane.

        :getter: Returns the beam parameter at the node in the
                 tangential plane.
        :setter: Sets the beam parameter at the node in the
                 tangential plane.
        """
        return self.__qx[0]

    @qx.setter
    def qx(self, value):
        # case: node.qx = (qx, QSetMode.FOO)
        if hasattr(value, '__getitem__') and not isinstance(value[1], complex):
            try: self.__qx = (self.__q_set_check(value[0]), value[1])
            except TypeError: raise
        # case: node.qx = qx
        else:
            try: self.__qx = (self.__q_set_check(value), QSetMode.USER)
            except TypeError: raise

    @property
    def qy(self):
        """Beam parameter value in the sagittal plane.

        :getter: Returns the beam parameter at the node in the
                 sagittal plane.
        :setter: Sets the beam parameter at the node in the
                 sagittal plane.
        """
        return self.__qy[0]

    @qy.setter
    def qy(self, value):
        # case: node.qy = (qy, QSetMode.FOO)
        if hasattr(value, '__getitem__') and not isinstance(value[1], complex):
            try: self.__qy = (self.__q_set_check(value[0]), value[1])
            except TypeError: raise
        # case: node.qy = qy
        else:
            try: self.__qy = (self.__q_set_check(value), QSetMode.USER)
            except TypeError: raise

    @property
    def attached_space(self):
        """A reference to the :class:`.Space`
        object attached to this node.

        :getter: Returns a reference to the :class:`.Space`
                 object attached to the node (read-only).
        """
        if self.__is_input:
            edges = self._model.network.in_edges(self)
        else:
            edges = self._model.network.out_edges(self)

        if not edges: return None

        _edges = list(edges)
        edge_data = self._model.network.get_edge_data(*(_edges[0]))

        return edge_data['owner']()
