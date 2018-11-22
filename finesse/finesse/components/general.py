"""
Top-level objects which specific optical, and otherwise, components
should inherit from.
"""

import numpy as np
import weakref

from abc import ABC
from copy import copy
from collections import OrderedDict
from scipy.special import jn
from finesse import ModelElement
from finesse.components.node import NodeType, NodeDirection, OpticalNode, MechanicalNode, Port
from finesse.CMatrix import SubMatrixView
from finesse.exceptions import NodeException
from finesse.freeze import canFreeze, Freezable
from finesse.utilities import check_name

class FrequencyGenerator(object):
    """
    The base class for components which generate optical frequencies.

    A component inheriting from this class will allow the model to query
    the component to ask what frequencies it wants to use. Frequency generation
    comes in the form of either a laser or something that modulates.
    """
    def __init__(self):
        """Constructs a new, empty instance of `FrequencyGenerator`."""
        super().__init__()
        self.__frequencies = OrderedDict()
        self.__requested_frequencies = OrderedDict()

    def _couples_frequency(self, connection, frequency_in, frequency_out):
        """
        This method returns whether this element is coupling frequencies for
        a particular connection.

        For example, a modulator would modulator frequencies when a field passes
        through it. Or a suspended mirror would couple the upper and
        lower sidebands on reflection due to radiation pressure effects.

        Parameters
        ----------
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

    def _register_frequency(self, name, value, order=0):
        """ Register a frequency with the model when added.

        This registers the elements intent to either be a source
        of a frequency or do some kind of modulation.

        Parameters
        ----------
        name : str
            Name of frequency
        value : float
            Frequency value [Hz]
        order: int
            0 if this is a source frequency, >0 if it is a
            modulation.

        Returns
        -------
        None
        """
        self.__requested_frequencies[name] = (value, order)

    def _registered_frequencies(self):
        """ Returns the frequencies this element has registered.

        Returns
        -------
        dict
            keys are the names of the frequencies, the values a tuple
            of (value, isModulation)
        """
        return copy(self.__requested_frequencies)

    def _on_response(self, name, granted, freqWeakRef):
        """
        Callback function that model calls to say whether requested
        frequency was granted or not. If so a weak reference to the
        frequency object is returned.

        Parameters
        ----------
        name: str
            Name of the frequency that the element requested
        granted : bool
            False if frequency request denied by the model
        freqWeakRef: Weakref.ref
            Weak reference to the assigned Frequency object

        Raises
        ------
        Exception
            If passed a name to a frequency this element did not
            ask for originally.
        """
        if name in self.__requested_frequencies:
            self.__frequencies[name] = freqWeakRef
        else:
            raise Exception("{} never requested a frequency called {}".format(self, name))

    def getf(self, name):
        """Get the Frequency object that has been requested.

        Once the model has been built and the frequency list has
        been constructed the Frequency objects will be sent to
        each element. The Frequency object reference can be
        fetched by name using this.

        Returns
        -------
        Frequency

        Raises
        ------
        NotFound
            If name does not match any requested frequencies here
        """
        return self.__frequencies[name]()


class Connector(ModelElement):
    """
    The base class for any component which connects nodes together.

    Internally it stores the nodes and the connections associated with the
    component. During the matrix build this class will then ensure that
    the matrix elements for each coupling requested are allocated and
    and the required matrix view for editing their values is retrieved.

    The inheriting class should call ``_register_node`` and ``_register_coupling``
    to define the connections it wants to use.
    """
    def __init__(self, name):
        """Constructs a new `Connector` instance with the specified `name`.

        Parameters
        ----------
        name : str
            Name of the new `Connector` instance.
        """
        super().__init__(name)

        #self.__nodes = Nodes()
        self.__connections = OrderedDict()
        self.__ports = OrderedDict()

    def __repr__(self):
        return "<'{}' @ {} ({})>".format(self.name, hex(id(self)), self.__class__.__name__)

    # def __nodes_of(self, node_type):
    #     return [node for node in self.__nodes if node.type == node_type]

    # @property
    # def optical_nodes(self):
    #     """The optical nodes stored by the connector.
    #
    #     :getter: Returns a list of the stored optical nodes.
    #     """
    #     return self.__nodes_of(NodeType.OPTICAL)
    #
    # @property
    # def mechanical_nodes(self):
    #     """The mechanical nodes stored by the connector.
    #
    #     :getter: Returns a list of the stored mechanical nodes (read-only).
    #     """
    #     return self.__nodes_of(NodeType.MECHANICAL)
    #
    # @property
    # def electrical_nodes(self):
    #     """The electrical nodes stored by the connector.
    #
    #     :getter: Returns a list of the stored electric nodes (read-only).
    #     """
    #     return self.__nodes_of(NodeType.ELECTRICAL)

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

    def is_connected(self, portNumber):
        """
        Returns true if the port number specified is connected to anything
        else at this element. To test this is checks whether the output
        node of the port goes to anything. The input port is not relied
        upon as internal connections can also exist within the element.

        Returns
        -------
        bool
            True if the port number specified is connected at this element.

        Raises
        ------
        Exception
            Raised if the element doesn't have the port number requested.
        """
        raise NotImplemented()
        if portNumber in self.ports:
            return len(set(self._model.network.neighbors(self.nodes['n%io' % portNumber ]))) > 0
        else:
            raise Exception("Port number {} not available at component {}".format(portNumber, self.name))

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
            raise Exception("Port name %s already exists as an attribute in of this object" % name)
        
        p = Port(name, self, type)
        self.__ports[name] = p
        
        #self._unfreeze()
        assert(not hasattr(self, name))
        setattr(self, name, p)
        #self._freeze()

    @property
    def _registered_connections(self):
        return copy(self.__connections)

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
            nodes.extend(port.nodes())
            
        return tuple(nodes)
    
    # @property
    # def _registered_nodes(self):
    #     """
    #     Retrieves a copy of the nodes of the component.
    #
    #     Returns
    #     -------
    #     nodes_copy : :class:`.Nodes`
    #         A copy of the node objects.
    #     """
    #     return copy(self.__nodes)

    # def _register_mech_node(self, name, mech_node=None):
    #     """
    #     Each element is responsible for keeping a record of what nodes
    #     it will want to use. When added to a Model, it will request
    #     from each element what nodes it wants to use and then include
    #     it.
    #
    #     An MechanicalNode represents a mechanical degree of freedom of the
    #     component. A port is a pair of Nodes, one input and one ouput.
    #
    #     Parameters
    #     ----------
    #     name : str
    #         Name of mechanical motion
    #
    #     mech_node : MechanicalNode (optional)
    #         Rather than create a new Node, use one already connected
    #         to another element as a reference. Typically only used
    #         for connections.
    #     """
    #     if self._model is not None:
    #         raise Exception("Component has already been added to a model")
    #
    #     if mech_node is None:
    #         mech_node = MechanicalNode(check_name(name), self)
    #
    #     name = mech_node.name
    #
    #     if name in self.__nodes:
    #         raise Exception("MechanicalNode called {} already added to component {}".format(mech_node.name, self.name))
    #
    #     self.__nodes[name] = mech_node

    # def _register_opt_node(self, name, port, type, optical_node=None):
    #     """
    #     Each element is responsible for keeping a record of what nodes
    #     it will want to use. When added to a Model, it will request
    #     from each element what nodes it wants to use and then include
    #     it.
    #
    #     An OpticalNode represents fields travelling in one direction in a
    #     model. A port is a pair of Nodes, one input and one ouput.
    #
    #     You can also register that you want to use an existing Node
    #     that has been created by another element. This allows this
    #     element to redefine what that node means to them. The primary
    #     use of this is for Space elements, which connect two other
    #     Components together. In this case, what the input node for
    #     the space is the output node of the components, and vice-versa.
    #
    #     Parameters
    #     ----------
    #     name : str
    #         Name of this node
    #     port : Port
    #         Port object to associate this node with
    #     type : str
    #         Either "input" or "output" for direction of field relative to
    #         the component
    #     optical_node : Node (optional)
    #         Rather than create a new Node, use one already connected
    #         to another element as a reference. Typically only used
    #         for space components.
    #     """
    #     if self._model is not None:
    #         raise Exception("Component has already been added to a model")
    #
    #     if port not in self.ports:
    #         raise Exception("Port object is not available for this component")
    #
    #     if type == NodeDirection.INPUT:
    #         is_input = True
    #     elif type == NodeDirection.OUTPUT:
    #         is_input = False
    #     else:
    #         raise Exception("Optical node direction must be either NodeDirection.INPUT or NodeDirection.OUTPUT")
    #
    #     if optical_node is None:
    #         optical_node = OpticalNode(name, self, is_input)
    #     else:
    #         assert(name == optical_node.name)
    #         name = optical_node.name
    #
    #     if name in self.__nodes:
    #         raise Exception("Node called `{}` already in component `{}`".format(optical_node.name, self.name))
    #
    #     if is_input:
    #         port._add_node(optical_node, 'i')
    #     else:
    #         port._add_node(optical_node, 'o')
    #
    #     self.__nodes[name] = optical_node

    # def _register_opt_node_in(self, port_number, optical_node=None):
    #     """
    #     Registers with a model that this element will want to use an
    #     optical input node.
    #     """
    #     self.__register_opt_node(port_number, True, optical_node=optical_node)
    #
    # def _register_opt_node_out(self, port_number, optical_node=None):
    #     """
    #     Registers with a model that this element will want to use an
    #     optical output node.
    #     """
    #     self.__register_opt_node(port_number, False, optical_node=optical_node)
    #
    # _register_opt_node_in.__doc__  += __register_opt_node.__doc__
    # _register_opt_node_out.__doc__ += __register_opt_node.__doc__

    # def node(self, name):
    #     """
    #     Gets a node at this component by its name.
    #
    #     Parameters
    #     ----------
    #     name : str
    #         Name of the node to retrieve.
    #
    #     Returns
    #     -------
    #     node : :class:`.Node`
    #         Node corresponding to the specified `name`.
    #     """
    #     return self.__nodes[name]


    def _register_node_coupling(self, name, from_node, to_node):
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

            self._register_node_coupling("a11", 1, 1)

        this will take the input of port 1 and connect it to
        the output of port 1 and will be referenced to as
        'a11'. For a Mirror component, this would be a reflection.

        Parameters
        ----------
        name : str
            Name of the connection
        from_port : int
            Port number, uses the input node at this port
        to_port : int
            Port number, uses the output node at this port
        """
        if self._model is not None:
            raise Exception("Component has already been added to a model")

        if name in self.__connections:
            raise Exception("Connection called {} already set at component {}".format(self.name, name))
        
        if from_node.port.name not in self.__ports:
            raise Exception("Node {}.{} is not available at component `{}`".format(from_node.port.name, from_node.name, self.name))

        if to_node.port.name not in self.__ports:
            raise Exception("Node {}.{} is not available at component `{}`".format(to_node.port.name, to_node.name, self.name))

        self.__connections[name] = (from_node, to_node)


    def _ABCD_prechecks(self, from_node, to_node):
        """Performs common checks on `from_node` and `to_node`
        before allowing an ABCD matrix computation to proceed.

        Checks that `from_node` and `to_node` are contained within
        the associated components' ``nodes.values()`` attribute. Also
        checks that `from_node` and `to_node` are not both inputs or
        both outputs.

        Parameters
        ----------
        from_node : :class:`.Node`
            Node to trace from.

        to_node : :class:`.Node`
            Node to trace to.

        Raises
        ------
        Exception
            If either `from_node` or `to_node` are not in ``self.nodes.values()``
            or if `from_node` and `to_node` are both inputs or both outputs.
        """
        if from_node not in self.nodes.values():
            raise NodeException(
                "Node {} is not associated with component {}".format(from_node, self),
                from_node
            )

        if to_node not in self.nodes.values():
            raise NodeException(
                "Node {} is not associated with component {}".format(to_node, self),
                to_node
            )

        if from_node.is_input and to_node.is_input:
            raise NodeException(
                "Cannot compute ABCD matrix when from_node"
                "and to_node are both input nodes.",
                [from_node, to_node]
            )

        if not from_node.is_input and not to_node.is_input:
            raise NodeException(
                "Cannot compute ABCD matrix when from_node"
                "and to_node are both output nodes.",
                [from_node, to_node]
            )

    def ABCD(self, from_node, to_node, direction='x'):
        """ABCD matrix computation for a generic component, simply returns
        a 2x2 identity matrix.

        This is a convenience function which prevents needing to implement an
        identical method for a component which doesn't modify the beam parameter.

        Parameters
        ----------
        from_node : :class:`.Node`
            Node to trace from.

        to_node : :class:`.Node`
            Node to trace to.

        direction : str
            Direction of ABCD matrix computation, default is 'x'. Note the
            ABCD matrix returned is dimension-independent in the generic case,
            thus this method will return the same result for both 'x' and 'y'.

        Returns
        -------
        out : :class:`numpy.matrix`
            The 2x2 identity matrix.

        Raises
        ------
        err : :class:`.NodeException`
            If either `from_node` or `to_node` are not in ``self.nodes.values()``
            or if `from_node` and `to_node` are both inputs or both outputs.
        """
        self._ABCD_prechecks(from_node, to_node)
        return np.matrix(
            [
                [1.0, 0.0],
                [0.0, 1.0]
            ]
        )

class Surface(ABC, Connector):
    """
    An abstract optical surface interface providing an object with common properties
    for :class:`.Mirror` and :class:`.Beamsplitter` to inherit from.
    """
    def __init__(self, name, R, T, phi, Rc=np.inf):
        """
        Parameters
        ----------
        name : str
            Name of newly created `Mirror` instance.

        R : float, optional
            Reflectivity of the mirror, default is 0.5.

        T : float, optional
            Transmittance of the mirror, default is 0.5.

        phi : float, optional
            Tuning of the mirror (in degrees), default is 0.0.

        Rc : float or container of two floats
            The radius of curvature of the mirror (in metres), default
            is a flat mirror (`Rc=np.inf`). Astigmatic mirrors can also
            be set with `(Rcx, Rcy)`.
        """
        super().__init__(name)

        self.R = R
        self.T = T
        self.phi = phi
        self.Rc = Rc

    @property
    def R(self):
        """The reflectivity of the surface.

        :getter: Returns the surface reflectivity.
        :setter: Sets the surface transmissivity.
        """
        return self._r * self._r

    @R.setter
    def R(self, value):
        self._r = np.sqrt(value)

    @property
    def T(self):
        """The transmissivity of the surface.

        :getter: Returns the surface transmissivity.
        :setter: Sets the surface transmissivity.
        """
        return self._t * self._t

    @T.setter
    def T(self, value):
        self._t = np.sqrt(value)
        self._it = 1j * self._t

    @property
    def phi(self):
        """The microscopic tuning of the surface.

        :getter: Returns the surface tuning.
        :setter: Sets the surface tuning.
        """
        return self._phi

    @phi.setter
    def phi(self, value):
        self._phi = value

    @property
    def Rc(self):
        """The radius of curvature of the mirror in metres. If the
        mirror is astigmatic this is a tuple of the tangential and
        sagittal radii of curvature.

        :getter: Returns the radius of curvature of the mirror in metres (a
                 tuple of values if the mirror is astigmatic).

        :setter: Sets the radius of curvature.

        Examples
        --------
        The following sets the radii of curvature of an object `obj`, which
        is a sub-instance of `Surface`, in both directions to 2.5 m:

        >>> obj.Rc = 2.5

        Whilst this would set the radius of curvature in the x-direction (tangential
        plane) to 2.5 and the radius of curvature in the y-direction (sagittal plane)
        to 2.7:

        >>> obj.Rc = (2.5, 2.7)
        """
        if self._Rcx == self._Rcy:
            return self._Rcx
        return (self._Rcx, self._Rcy)

    @Rc.setter
    def Rc(self, value):
        if hasattr(value, "__getitem__"):
            self._Rcx = value[0]
            self._Rcy = value[1]
        else:
            self._Rcx = value
            self._Rcy = value

    @property
    def Rcx(self):
        """Radius of curvature of the mirror for the tangential
        plane in metres.

        :getter: Returns the tangential plane radius of curvature.
        :setter: Sets the tangential plane radius of curvature.
        """
        return self._Rcx

    @Rcx.setter
    def Rcx(self, value):
        self._Rcx = value

    @property
    def Rcy(self):
        """Radius of curvature of the mirror for the sagittal
        plane in metres.

        :getter: Returns the sagittal plane radius of curvature.
        :setter: Sets the sagittal plane radius of curvature.
        """
        return self._Rcy

    @Rcy.setter
    def Rcy(self, value):
        self._Rcy = value
