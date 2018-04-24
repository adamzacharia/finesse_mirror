from collections import OrderedDict
import numpy as np
import weakref
from pyfinesse.CMatrix import SubMatrixView
from pyfinesse.freeze import canFreeze, Freezable
from pyfinesse.utilities import check_name

class Frequency(object):
    def __init__(self, name):
        self.__name = check_name(name)
        self.f = 0
    @property
    def name(self): return self.__name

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
    def __init__(self, component, name):
        self.component = weakref.ref(component)
        self.name = check_name(name)
        
    def __repr__(self):
        return "<Node {}.{}>".format(self.component().name, self.name)
    
    def _setup(self, index, Nf, Nhom):
        self._index = index
        self._Nf = Nf
        self._Nhom = Nhom
    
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

class Connector(object):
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
        self.__name = check_name(name)
        self.__nodes = Nodes()
        self.__connections = OrderedDict()
        self.__model = None   
    
    @property
    def name(self): return self.__name
    
    @property
    def nodes(self): return self.__nodes
    
    @property
    def _registeredConnections(self): return self.__connections.copy()
    
    @property
    def _registeredNodes(self): return self.__nodes
        
    @property
    def _model(self):
        """
        Internal reference to the model this component has been added to.
        """
        if self.__model is None:
            return None
        else:
            return self.__model()
    
    def _registerNode(self, name, node=None):
        if self._model is not None:
            raise Exception("Component has already been added to a model")
            
        if name in self.__nodes:
            raise Exception("Node called {} already in component {}".format(self.name, name))
            
        if node is not None:
            self.__nodes[name] = node
        else:
            self.__nodes[name] = Node(self, name)
        
    def node(self, name):
        """
        Gets a node at this component by it's name.

        :returns: Name of the node.
        """
        return self.__nodes[name]
    
    def _setModel(self, model):
        """
        Not user-callable
        
        Model calls this to associate itself with the component
        """
        if self.__model is not None:
            raise Exception("Model is already set for this component")
            
        self.__model = weakref.ref(model)
         
    def _registerNodeCoupling(self, name, From, To):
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
    Base class for all optical-type components.

    :param name: Name/identifier of the component.
    :type name: str
    """
    def __init__(self, name):
        super().__init__(name)
             
    def _initBuild(self, M):
        """
        TODO:
            - Add frequency coupling input for RF modulations
        """
                
        # Create a list for storing the matrix views
        for name in self._registeredConnections:
            # Could probably be a fixed sized array here...
            setattr(self, "_" + name, [])
            
        # For each frequency we need to request a matrix of HOM
        for freq in range(len(self._model.frequencies)):
            for name in self._registeredConnections:
                nio = self._registeredConnections[name] # (input, output)
                
                idx = nio[0].findex(freq)
                odx = nio[1].findex(freq)
                
                # Then we get a view of the underlying matrix which
                # we set the values with. Store one for each
                # frequency
                getattr(self, "_" + name).append(SubMatrixView(M, idx, odx, "{}__{}__{}".format(self.name, name, freq)))

class Space(Connector):
    """
    A class representing a space between two components in the
    interferometer configuration, with a given length and index
    of refraction.

    :param compA: First component to connect (source).
    :type compA: pyfinesse.components.Component
    :param portA: Index of ``compA`` port to connect from.
    :type portA: int
    :param compB: Second component to connect (target).
    :type compB: pyfinesse.components.Component
    :param portB: Index of ``compB`` port to connect to.
    :type portB: int
    :param name: Name/identifier of space.
    :type name: str
    :param L: Length of space.
    :type L: float
    :param nr: Index of refraction of space.
    :type nr: float
    """
    def __init__(self, compA, portA, compB, portB, name=None, L=0, nr=1):
        if name is None:
            name = "s_{}_{}".format(compA.name, compB.name)
        
        super().__init__(name)
        
        portA = int(portA)
        portB = int(portB)
        
        self.nr = nr
        self.L  = L
        
        FromA = "{}o".format(portA)
        FromB = "{}o".format(portB)
        ToA   = "{}i".format(portA)
        ToB   = "{}i".format(portB)
        
        # This differs to how a component works.
        # A space doesn't own the Node, it just creates a reference to a node
        # already created by a component
        self._registerNode("1i", compA.node(ToA))
        self._registerNode("1o", compA.node(FromA))
        self._registerNode("2i", compB.node(ToB))
        self._registerNode("2o", compB.node(FromB))
        
        self._registerNodeCoupling("a12", "1o", "2i")
        self._registerNodeCoupling("a21", "2o", "1i")
        
    @property
    def L(self): return self.__L
    @L.setter
    def L(self, value): self.__L = value
    @property
    def nr(self): return self.__nr
    @nr.setter
    def nr(self, value): self.__nr = value
    def ABCD(self, from_node, to_node, direction='x'):
        """Computes and returns the ABCD matrix of this space component. This is
        given by,

        .. math::
            M_{s} = \\begin{pmatrix} 
                        1 & \\frac{L}{n_r} \\\ 
                        0 & 1 
                    \\end{pmatrix},

        where :math:`L` is the length of the space and :math:`n_r` is the index
        of refraction.

        :param from_node: Node to compute ABCD matrix from.
        :type from_node: str
        :param to_node: Node to compute ABCD matrix to.
        :type to_node: str
        :param direction: Direction of ABCD matrix computation.
        :type direction: str
        :returns: The ABCD matrix (``np.matrix``) for this space object.
        """
        return np.matrix([[1.0, self.L/self.nr], [0.0, 1.0]])
    def _initBuild(self, M):
        # Create a list for storing the matrix views
        for name in self._registeredConnections:
            # Could probably be a fixed sized array here...
            setattr(self, "_" + name, [])
        
        # For each frequency we need to request a matrix of HOM
        for freq in range(len(self._model.frequencies)):
            for name in self._registeredConnections:
                nio = self._registeredConnections[name]
                
                idx = nio[0].findex(freq)
                odx = nio[1].findex(freq)
                
                # Then we get a view of the underlying matrix which
                # we set the values with. Store one for each frequency
                getattr(self, "_" + name).append(SubMatrixView(M, idx, odx, "{}__{}__{}".format(self.name, name, freq)))    
        
    def _fillMatrix(self, M):
        I = np.eye(len(self._model.homs), dtype=np.complex128)
        
        for freq in range(len(self._model.frequencies)):
            self._a12[freq][:] = I
            self._a21[freq][:] = I

class Laser(Component):
    def __init__(self, name):
        super().__init__(name)
        
        self._registerNode('1i')
        self._registerNode('1o')
        
        self.__f = Frequency(name)
        
    def _onAdd(self, model):
        model.add(self.__f)
        
    @property
    def P(self): return self.__P
    @P.setter
    def P(self, value): self.__P = value
    
    @property
    def f(self): return self.__f.f
    @f.setter
    def f(self, value): self.__f.f = float(value)
        
    def _fillMatrix(self, M):
        pass
        
    def _fillRHS(self):
        pass
<<<<<<< HEAD:cython_matrix/run.py
          
          
          
          
            
=======

>>>>>>> ee9b41e1f299ff0c7c042aec9937804ad1ddf386:development/pyfinesse/components.py
class Mirror(Component):
    def __init__(self, name, R=0.5, T=0.5, phi=0):
        super().__init__(name)
        
        self.__r = np.sqrt(R)
        self.__t = np.sqrt(T)
        self.__phi = phi
        
        # Here we register that fact this component will
        # want to have some nodes as well as well as
        # the couplings between them
        self._registerNode('1i')
        self._registerNode('1o')
        self._registerNode('2i')
        self._registerNode('2o')
        
        self._registerNodeCoupling("a11", "1i", "1o")
        self._registerNodeCoupling("a22", "2i", "2o")
        self._registerNodeCoupling("a12", "1i", "2o")
        self._registerNodeCoupling("a21", "2i", "1o")
    
    @property
    def R(self): return self.__r**2
    @R.setter
    def R(self, value): self.__r = np.sqrt(value)
    
    @property
    def T(self): return self.__t**2
    @T.setter
    def T(self, value): self.__t = np.sqrt(value)
    
    @property
    def L(self): return 1 - self.__r**2 - self.__t**2
    
    @property
    def phi(self): return self.__phi
    @phi.setter
    def phi(self, value): self.__phi = value
    def _initBuild(self, M):
        # super initBuild does some important stuff
        # so make sure we call it when overriding
        super()._initBuild(M)
        self.K11 = np.eye(len(self._model.homs))
        self.K12 = np.eye(len(self._model.homs))
        self.K21 = np.eye(len(self._model.homs))
        self.K22 = np.eye(len(self._model.homs))
        
    def _fillMatrix(self, M):
        for freq in range(len(self._model.frequencies)):
            # Is this using lots of memory reallocation when
            # multiplying numpy matrix then passing to function
            tuning  = np.exp( 1j * self.phi)
            ctuning = tuning.conj()
            self._a11[freq][:] = (self.__r * tuning)  * self.K11 
            self._a22[freq][:] = (self.__r * ctuning) * self.K22
            self._a12[freq][:] = 1j * self.__t * self.K12
            self._a21[freq][:] = 1j * self.__t * self.K21
