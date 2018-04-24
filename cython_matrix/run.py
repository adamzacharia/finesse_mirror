from CMatrix import SubMatrixView, KLUMatrix

import networkx as nx
import matplotlib.pyplot as plt
import weakref
import numpy as np
import re

from collections import OrderedDict
from copy import deepcopy,copy

import warnings

__reNameCheck = re.compile("^[a-zA-Z0-9_]*$")

def checkName(name):
    if not __reNameCheck.match(name):
        raise Exception("Name `{}` is not valid. Alphanumeric and underscores only".format(name))
        
    return name

def canFreeze(cls):
    
    def _freeze(self): self.__dict__["____FROZEN____"] = True
    def _unfreeze(self): self.__dict__["____FROZEN____"] = False
    
    def frozensetattr(self, name, value):
        if "____FROZEN____" in self.__dict__ and self.__dict__["____FROZEN____"] and not hasattr(self, name):
            if hasattr(self, "name"):
                n = self.name
            elif hasattr(self, "__name"):
                n = self.__name
            else:
                n = self.__class__.__name__
                
            raise TypeError("'%s' does not have attribute called '%s'" % (n, name))
            
        super(cls, self).__setattr__(name, value)

    cls.__setattr__ = frozensetattr
    cls._freeze = _freeze
    cls._unfreeze = _unfreeze
    
    return cls
    
@canFreeze
class Freezable(object):
    def __init__(self):
        self._freeze()
    
class Frequency(object):
    def __init__(self, name):
        self.__name = checkName(name)
        self.f = 0
    
    @property
    def name(self): return self.__name
    
@canFreeze
class Model(object):
    def __init__(self):
        self.__network     = nx.DiGraph()
        self.__components  = OrderedDict()
        self.__frequencies = OrderedDict()
        self.__homs        = []
        self.__M           = KLUMatrix("Carrier")
        self.__spaces      = Freezable()
        
        self._freeze()
        
    @property
    def network(self): return self.__network    
    
    @property
    def homs(self): return self.__homs
    
    @property
    def frequencies(self): return self.__frequencies
    
    @property
    def spaces(self): return self.__spaces
    
    def add(self, obj):
        if isinstance(obj, Component):
            if nx.is_frozen(ifo.network):
                raise Exception("Matrix has been built")
                
            if obj._model == self:
                raise Exception("Component {} already thinks it is attached to this model".format(obj.name))    
            
            if obj.name in self.__components:
                raise Exception("Component with name {} already added to this model".format(obj.name))
                
            for _ in obj._registeredNodes.values()  :
                self.__addNode(_)
            
            for _ in obj._registeredConnections:
                From, To = obj._registeredConnections[_]
                
                self.__addConnection(_, From, To, obj)
                
            self.__components[obj] = len(self.__components)
            
            if hasattr(obj, '_onAdd'):
                obj._onAdd(self)
            
            # Tell component to associate itself with this model
            obj._setModel(self)
            
            self._unfreeze()
            
            if hasattr(self, obj.name):
                raise Exception("Not a valid component name. An attribute called {} already exists for the Model".format(obj.name))

            setattr(self, obj.name, obj)
                
            self._freeze()
            
        elif isinstance(obj, Space):
            if nx.is_frozen(ifo.network):
                raise Exception("Matrix has been built")
            
            if obj._model == self:
                raise Exception("Component {} already thinks it is attached to this model".format(obj.name))    
            
            # Tell component to associate itself with this model
            obj._setModel(self)
            
            for _ in obj._registeredConnections:
                From, To = obj._registeredConnections[_]
                self.__addConnection(_, From, To, obj)
                
            self.__spaces._unfreeze()
            
            if hasattr(self, obj.name):
                raise Exception("Space name {} already added".format(obj.name))

            setattr(self.__spaces, obj.name, obj)
            self.__spaces._freeze()
            
            
        elif isinstance(obj, Frequency):
            
            self.__frequencies[obj.name] = obj
            
        else:
            raise Exception("Could not add object {}".format(str(obj)))
            
    
    def __addNode(self, node):
        if nx.is_frozen(ifo.network):
            raise Exception("Matrix has been built")
            
        if not self.network.has_node(node):
            self.network.add_node(node)
        else:
            raise Exception("Node {} already added".format(node))

    def __addConnection(self, name, From, To, owner):
        if nx.is_frozen(ifo.network):
            raise Exception("Matrix has been built")
            
        for _ in [From, To]:
            if not self.network.has_node(_):
                raise Exception("Node {} hasn't been added".format(_))
            
        self.network.add_edge(From, To, name=name, owner=weakref.ref(owner), length=1)
        
    def connect(self, compA, portA, compB, portB, name=None, L=0, nr=1):
        if nx.is_frozen(ifo.network):
            raise Exception("Matrix has been built")
        if compA not in self.__components:
            raise Exception("Component {} is not in this model".format(compA.name))
        if compB not in self.__components:
            raise Exception("Component {} is not in this model".format(compB.name))
            
        s = Space(compA, portA, compB, portB, name=name, L=L, nr=nr)
        
        self.add(s)
        
    def numEquations(self):
        return len(self.network.nodes) * len(self.__frequencies) * len(self.__homs)

    def printMatrix(self):
        #if not self.__M.numEquations:
        #    raise Exception("Matrix has not been built yet")
            
        self.__M.printMatrix()
     
    def plotGraph(self):
        pos = nx.spring_layout(self.network, weight='length')
        nx.draw(self.network, pos)
        plt.show()
         
    def build(self):
        if nx.is_frozen(self.network):
            raise Exception("Model has already been built")
            
        nx.freeze(self.network)
        
        Nf   = len(self.__frequencies)
        Nhom = len(self.__homs)

        for i, n in enumerate(self.network.nodes):
            n._setup(i, Nf, Nhom)
            
            # Add in the diagonal elements of the matrix
            for freq in range(Nf):
                self.__M.addDiagonalSubMatrix(n.findex(freq), n.findex(freq), u"I")
        
        _done = {}
        
        for owner in nx.get_edge_attributes(ifo.network, 'owner').values():
            if owner not in _done:
                owner()._initBuild(self.__M)
                _done[owner] = True
            
        
        self.__M.construct(Nhom)

        _done = {}
        
        for owner in nx.get_edge_attributes(ifo.network, 'owner').values():
            if owner not in _done:
                owner()._fillMatrix(self.__M)
                _done[owner] = True
        
        self.__M.factor()



    def step(self):
        self.__M.clearRHS()
        
        for comp in self.__components:
            if hasattr(comp, "_fillRHS"):
                comp._fillRHS()
                
        return self.__M.solve()



class Nodes(Freezable):
    """
    This contains the nodes at a component. The nodes can be access like:
        ifo.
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
        self.name = checkName(name)
        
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
    
    The inheriting class should call _registerNode and _registerCoupling
    to define it's connections.
    """
    def __init__(self, name):
        self.__name = checkName(name)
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
    @L.setter
    def nr(self, value): self.__nr = value
      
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


ifo = Model()


ifo.homs.append('00')
ifo.homs.append('00')

l1 = Laser('l1')
m1 = Mirror("m1", R=0.9, T=0.1)
m2 = Mirror("m2", R=1,   T=0)

ifo.add(l1)
ifo.add(m1)
ifo.add(m2)

ifo.connect(l1, 1, m1, 1)
ifo.connect(m1, 2, m2, 1)

ifo.build()

#ifo.printMatrix()

out = ifo.step()

print(out)






