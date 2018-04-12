from collections import OrderedDict
import networkx as nx
import weakref
from CMatrix import KLUMatrix
from components import Component, Frequency, Space
from freeze import canFreeze, Freezable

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
            if nx.is_frozen(self.__network):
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
            if nx.is_frozen(self.__network):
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
        if nx.is_frozen(self.__network):
            raise Exception("Matrix has been built")
            
        if not self.network.has_node(node):
            self.network.add_node(node)
        else:
            raise Exception("Node {} already added".format(node))

    def __addConnection(self, name, From, To, owner):
        if nx.is_frozen(self.__network):
            raise Exception("Matrix has been built")
            
        for _ in [From, To]:
            if not self.network.has_node(_):
                raise Exception("Node {} hasn't been added".format(_))
            
        self.network.add_edge(From, To, name=name, owner=weakref.ref(owner), length=1)
        
    def connect(self, compA, portA, compB, portB, name=None, L=0, nr=1):
        if nx.is_frozen(self.__network):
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
        import matplotlib.pyplot as plt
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
        
        for owner in nx.get_edge_attributes(self.__network, 'owner').values():
            if owner not in _done:
                owner()._initBuild(self.__M)
                _done[owner] = True
            
        
        self.__M.construct(Nhom)

        _done = {}
        
        for owner in nx.get_edge_attributes(self.__network, 'owner').values():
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