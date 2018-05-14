import numpy as np
import weakref

from copy import copy
from collections import OrderedDict
from scipy.special import jn
from finesse import ModelElement
from finesse.components.node import Nodes, Node
from finesse.CMatrix import SubMatrixView
from finesse.freeze import canFreeze, Freezable
from finesse.utilities import check_name



class FrequencyGenerator(object):
    """
    Components that generate optical frequencies should inherit this.
    It will allow the model to query the component to ask what frequencies
    it wants to use.

    Frequency generation comes in the form of either a laser or something
    that modulates.
    """

    def __init__(self):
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
        frequency_in : finesse.Frequency
            Input frequency 
        frequency_out : finesse.Frequency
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
        """ Get the Frequency object that has been requested.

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
    Components that connect nodes together should inherit this class.
    Internally it stores the nodes and the connections associated with the
    component. During the matrix build this class will then ensure that
    the matrix elements for each coupling requested are allocated and
    and the required matrix view for editing their values is retrieved.

    The inheriting class should call ``_register_node`` and ``_register_coupling``
    to define the connections it wants to use.
    """
    def __init__(self, name):
        super().__init__(name)

        self.__nodes = Nodes()
        self.__connections = OrderedDict()
        self.__ports = set()

    def __repr__(self):
        return "<'{}' @ {} ({})>".format(self.name, hex(id(self)), self.__class__.__name__)

    @property
    def nodes(self): return self.__nodes

    @property
    def ports(self):
        """
        Read-only tuple of the ports available at this object
        """
        return tuple(self.__ports)

    def is_connected(self, portNumber):
        """
        Returns true if the port number specified is connected to anything
        else at this element. To test this is checks whether the output
        node of the port goes to anything. The input port is not relied
        upon as internal connections can also exist within the element.

        Returns
        -------
        bool
            ``True`` if the port number specified is connected at this element.

        Raises
        ------
        Exception
            Raised if the element doesn't have the port number requested.
        """
        if portNumber in self.ports:
            return len(set(self._model.network.neighbors(self.nodes['n%io' % portNumber ]))) > 0
        else:
            raise Exception("Port number {} not available at component {}".format(portNumber, self.name))

    @property
    def _registered_connections(self):
        return copy(self.__connections)

    @property
    def _registered_nodes(self):
        """
        Returns
        -------
        A copy of the Node objects
        """
        return copy(self.__nodes)


    def _register_node(self, port_number, is_input, node=None):
        """
        Registers with a model that this element will want to use a node.
        
        Each element is responsible for keeping a record of what nodes
        it will want to use. When added to a Model, it will request 
        from each element what nodes it wants to use and then include
        it. 
        
        A Node represents fields travelling in one direction in a 
        model. A port is a pair of Nodes, one input and one ouput.
        
        You can also register that you want to use an existing Node
        that has been created by another element. This allows this
        element to redefine what that node means to them. The primary
        use of this is for Space elements, which connect two other
        Components together. In this case, what the input node for 
        the space is the output node of the components, and vice-versa.
        
        Parameters
        ----------
        port_number : int (port_number > 0)
            Port number this node is associated with.
        is_input : bool
            True if this is an input node to this element
        node : Node (optional)
            Rather than create a new Node, use one already connected
            to another element
        """
        if self._model is not None:
            raise Exception("Component has already been added to a model")

        assert(port_number > 0)
        self.__ports.add(port_number)

        if node is None:
            node = Node(self, port_number, is_input)
            name = node.name
        else:
            if is_input:
                name = "n%ii" % port_number
            else:
                name = "n%io" % port_number
            
        if name in self.__nodes:
            raise Exception("Node called {} already in component {}".format(node.name, self.name))

        self.__nodes[name] = node
        
    def node(self, name):
        """
        Gets a node at this component by its name.

        Parameters
        ----------
        name : str
            Name of the node to retrieve.

        Returns
        -------
        finesse.components.node.Node
            Node corresponding to specified name.
        """
        return self.__nodes[name]

    def _register_node_coupling(self, name, from_port, to_port):
        """
        Registers that this element will connect the output of
        one of its nodes to the input of another.
        
        Each element is responsible for requesting connections
        to be made within a Model. In practice this means the
        model will allocate the required matrix elements for
        this element to fill in.
        
        Once the model knows which connections the element 
        will want, when it builds the matrix it will provide
        this element with a SubMatrixView. This will be added
        to the element under the name "_name", for example:
        
            self._register_node_coupling("a11", 1, 1)
        
        will mean the attribute:
            
            self._a11
        
        will be added to this element once the matrix is built.
        This will take the input of port 1 and connect it to
        the output of port 1. For a Mirror component, this
        would be a reflection.
        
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
        
        for _ in [from_port, to_port]:
            if from_port not in self.ports:
                raise Exception("Port {} not valid at {} (Available {})".format(from_port, self.name, self.ports))
        
        from_node = "n%si" % from_port
        to_node   = "n%so" % to_port
        
        if from_node not in self.__nodes:
            raise Exception("Node {} has not been registered at {}".format(from_node, self.name))

        if to_node not in self.__nodes:
            raise Exception("Node {} has not been registered at {}".format(from_node, self.name))

        self.__connections[name] = (self.node(from_node), self.node(to_node))
    
    def _ABCD_prechecks(self, from_node, to_node):
        """Performs common checks on `from_node` and `to_node`
        before allowing an ABCD matrix computation to proceed.

        Checks that `from_node` and `to_node` are contained within
        the associated components' ``nodes.values()`` attribute. Also
        checks that `from_node` and `to_node` are not both inputs or
        both outputs.

        Parameters
        ----------
        from_node : finesse.components.node.Node
            Node to trace from.

        to_node : finesse.components.node.Node
            Node to trace to.

        Raises
        ------
        Exception
            If either `from_node` or `to_node` are not in ``self.nodes.values()``
            or if `from_node` and `to_node` are both inputs or both outputs.
        """
        # TODO: replace Exception with more specifc, suitable error type
        if from_node not in self.nodes.values():
            raise Exception("Node {} is not associated with component {}".format(
                from_node, self
            ))

        if to_node not in self.nodes.values():
            raise Exception("Node {} is not associated with component {}".format(
                to_node, self
            ))

        if from_node.is_input and to_node.is_input:
            raise Exception(("Cannot compute ABCD matrix when from_node "
                             "and to_node are both input nodes."))

        if not from_node.is_input and not to_node.is_input:
            raise Exception(("Cannot compute ABCD matrix when from_node "
                             "and to_node are both output nodes."))
        # TODO: need to either correct Node.attached_space or add check here
        # to prevent case of, e.g., from_node = 2o, to_node = 1i which returns
        # the same as from_node = 2i, to_node = 1o but makes no physical sense

    def ABCD(self, from_node, to_node, direction='x'):
        """ABCD matrix computation for a generic component, simply returns
        a 2x2 identity matrix.

        This is a convenience function which prevents needing to implement an
        identical method for a component which doesn't modify the beam parameter.

        Parameters
        ----------
        from_node : finesse.components.node.Node
            Node to trace from.

        to_node : finesse.components.node.Node
            Node to trace to.

        direction : str
            Direction of ABCD matrix computation, default is 'x'. Note the
            ABCD matrix returned is dimension-independent in the generic case,
            thus this method will return the same result for both 'x' and 'y'.

        Returns
        -------
        np.matrix
            The 2x2 identity matrix.

        Raises
        ------
        Exception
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