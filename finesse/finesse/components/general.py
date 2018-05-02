from collections import OrderedDict
from scipy.special import jn
import numpy as np
import weakref
from finesse.CMatrix import SubMatrixView
from finesse.freeze import canFreeze, Freezable
from finesse.utilities import check_name

class Nodes(Freezable):
    """
    This contains the nodes at a component.
    """
    def __init__(self):
        self.__nodes = {}

    def __contains__(self, key):
        return key in self.__nodes

    def __getitem__(self, key):
        return self.__nodes[key]

    def __setitem__(self, key, value):
        self.__nodes[key] = value
        self._unfreeze()
        setattr(self, "n" + key, value)
        self._freeze()

    def values(self):
        return self.__nodes.values()



class Node():
    def __init__(self, component, name, isInput):
        self.__component = weakref.ref(component)
        self.__name = check_name(name)
        self.__isInput = isInput
        
    def __repr__(self):
        return "<Node {}.{}>".format(self.component.name, self.name)

    def _setup(self, index, Nf, Nhom):
        self._index = index
        self._Nf = Nf
        self._Nhom = Nhom

    @property
    def name(self):
        return self.__name
    
    @property
    def is_input(self):
        """
        True if this is a node that goes into something, False if an output
        """
        return self.__isInput
    
    @property
    def component(self):
        """
        Returns component this node belongs to
        """
        return self.__component()

    @property
    def index(self):
        """
        Returns model unique index of this node. The index states where in the
        interferometer matrix this node appears.
        """
        return self._index

    def findex(self, freq):
        """
        Returns model unique index for a given frequency at this node
        """
        return self._index * self._Nf + freq

    def field(self, freq, hom=0):
        return self._index * (self._Nf * self._Nhom) + freq * self._Nhom + hom



class ModelElement(object):
    def __init__(self):
        self.__model = None
        
    @property
    def _model(self):
        """
        Internal reference to the model this component has been added to.
        """
        if self.__model is None:
            return None
        else:
            return self.__model()

    def _set_model(self, model):
        """
        Not user-callable

        Model calls this to associate itself with the component
        """
        if self.__model is not None:
            raise Exception("Model is already set for this component")

        self.__model = weakref.ref(model)
        
        
        
class FrequencyGenerator(ModelElement):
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
        self.__requestedFrequencies = OrderedDict()
        
    def _register_frequency(self, name, value, isModulation):
        """ Register a frequency with the model when added.
        
        This registers the elements intent to either be a source
        of a frequency or do some kind of modulation.
        
        Parameters
        ----------
        name : str
            Name of frequency
        value : float
            Frequency value [Hz]
        isModulation: bool
            True if this is a modulation frequency, False if it
            is a source.
        
        Returns
        -------
        None
        """
        self.__requestedFrequencies[name] = (value, isModulation)
        
        
    def _registered_frequencies(self):
        """ Returns the frequencies this element has registered.
        
        Returns
        -------
        dict
            keys are the names of the frequencies, the values a tuple
            of (value, isModulation)
        """
        return self.__requestedFrequencies.copy()
        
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
        if name in self.__requestedFrequencies:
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

    The inheriting class should call ``_registerNode`` and ``_registerCoupling``
    to define it's connections.
    """
    def __init__(self, name):
        super().__init__()
        
        self.__name = check_name(name)
        self.__nodes = Nodes()
        self.__connections = OrderedDict()
        self.__ports = set()
        
    def __repr__(self):
        return "<'{}' @ {} ({})>".format(self.name, hex(id(self)), self.__class__.__name__)
        
    @property
    def name(self): return self.__name

    @property
    def nodes(self): return self.__nodes
    
    @property
    def ports(self):
        """
        Read-only tuple of the ports available at this object
        """
        return tuple(self.__ports)
    
    def is_connected(self, portNumber):
        if portNumber in self.ports:
            return len(set(self._model.network.neighbors(self.nodes['%io' % portNumber ]))) > 0
        else:
            raise Exception("Port number {} not available at component {}".format(portNumber, self.name))
            
    @property
    def _registered_connections(self):
        return self.__connections.copy()

    @property
    def _registered_nodes(self):
        return self.__nodes


    def _register_node(self, port_number, isInput, node=None):
        if self._model is not None:
            raise Exception("Component has already been added to a model")

        assert(port_number > 0)
        
        name = "%i" % port_number

        self.__ports.add(port_number)
        
        if isInput:
            name += 'i'
        else:
            name += 'o'
            
        if name in self.__nodes:
            raise Exception("Node called {} already in component {}".format(self.name, name))

        if node is not None:
            self.__nodes[name] = node
        else:
            self.__nodes[name] = Node(self, name, isInput)

    def node(self, name):
        """
        Gets a node at this component by it's name.

        Parameters
        ----------
        name : str
            Name of the node to retrieve.

        Returns
        -------
        Node
            Node corresponding to specified name.
        """
        return self.__nodes[name]

    def _register_node_coupling(self, name, From, To):
        if self._model is not None:
            raise Exception("Component has already been added to a model")

        if name in self.__connections:
            raise Exception("Connection called {} already in component {}".format(self.name, name))

        if From not in self.__nodes:
            raise Exception("Node {} has not been registered at {}".format(From, self.name))

        if To not in self.__nodes:
            raise Exception("Node {} has not been registered at {}".format(From, self.name))

        self.__connections[name] = (self.node(From), self.node(To))

class Component(Connector):
    """
    Base class for all optical-type components (e.g. mirrors,
    modulators, beamsplitters etc.)

    Parameters
    ----------
    name : str
        Name/identifier of the component.
    """
    def __init__(self, name):
        super().__init__(name)

    def _init_build(self, M):
        # Create a list for storing the matrix views
        for name in self._registered_connections:
            # Could probably be a fixed sized array here...
            setattr(self, "_" + name, [])

        # For each frequency we need to request a matrix of HOM
        for freq in range(len(self._model.frequencies)):
            for name in self._registered_connections:
                nio = self._registered_connections[name] # (input, output)

                idx = nio[0].findex(freq)
                odx = nio[1].findex(freq)

                # Then we get a view of the underlying matrix which
                # we set the values with. Store one for each
                # frequency
                getattr(self, "_" + name).append(SubMatrixView(M, idx, odx, "{}__{}__{}".format(self.name, name, freq)))