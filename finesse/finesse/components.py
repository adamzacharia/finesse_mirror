from collections import OrderedDict
from scipy.special import jn
import numpy as np
import weakref
from finesse.CMatrix import SubMatrixView
from finesse.freeze import canFreeze, Freezable
from finesse.utilities import check_name

class Frequency(object):
    def __init__(self, name, f=0, order=0):
        self.__name = check_name(name)
        self.f = f
        self.order = order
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
    def isInput(self):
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
    
    def isConnected(self, portNumber):
        if portNumber in self.ports:
            return len(set(self._model.network.neighbors(self.nodes['%io' % portNumber ]))) > 0
        else:
            raise Exception("Port number {} not available at component {}".format(portNumber, self.name))
            
    @property
    def _registeredConnections(self):
        return self.__connections.copy()

    @property
    def _registeredNodes(self):
        return self.__nodes

    @property
    def _model(self):
        """
        Internal reference to the model this component has been added to.
        """
        if self.__model is None:
            return None
        else:
            return self.__model()

    def _registerNode(self, port_number, isInput, node=None):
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
    Base class for all optical-type components (e.g. mirrors,
    modulators, beamsplitters etc.)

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
    :type compA: finesse.components.Component
    :param portA: Index of ``compA`` port to connect from.
    :type portA: int
    :param compB: Second component to connect (target).
    :type compB: finesse.components.Component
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
        self._registerNode(1, True, compA.node(ToA))
        self._registerNode(1, False, compA.node(FromA))
        self._registerNode(2, True, compB.node(ToB))
        self._registerNode(2, False, compB.node(FromB))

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
        r"""Computes and returns the ABCD matrix of this space component. This is
        given by,

        .. math::
            M_{s} = \begin{pmatrix}
                        1 & \frac{L}{n_r} \\
                        0 & 1
                    \end{pmatrix},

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
    def __init__(self, name, P, f):
        super().__init__(name)

        self._registerNode(1, True)
        self._registerNode(1, False)

        self.__P = P
        self.__f = Frequency(name, f)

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
        # TODO: Currently have to put in correct final state for this i.e.
        # minus sign if all is reflected - this needs fixing!
        self._model._M.set_rhs_value(list(self._model.frequencies.keys()).index(self.name),
                -np.sqrt(self.P))

class Mirror(Component):
    def __init__(self, name, R=0.5, T=0.5, phi=0):
        super().__init__(name)

        self.__r = np.sqrt(R)
        self.__t = np.sqrt(T)
        self.__phi = phi

        # Here we register that fact this component will
        # want to have some nodes as well as
        # the couplings between them
        self._registerNode(1, True)
        self._registerNode(1, False)
        self._registerNode(2, True)
        self._registerNode(2, False)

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

class Modulator(Component):
    def __init__(self, name, f, midx, order=1, mod_type="am", phase=0):
        super().__init__(name)

        if mod_type == "am" and order > 1:
            raise Exception("Amplitude modulation can only have order 1")
        self.__f = f
        self.frequencies = None
        self.frequency_diffs = None
        self.frequency_couplings = None
        self.midx = midx
        self.__order = order
        self.mod_type = mod_type

        # Here we register that fact this component will
        # want to have some nodes as well
        # the couplings between them
        self._registerNode('1i')
        self._registerNode('1o')
        self._registerNode('2i')
        self._registerNode('2o')

        self._registerNodeCoupling("a12", "1i", "2o")
        self._registerNodeCoupling("a21", "2i", "1o")

    def updateFrequencies(self, model=None):
        if model is None:
            model = self._model
        if self.frequencies is not None:
            for f in self.frequencies:
                model.remove(f)

        self.frequencies = []
        self.frequency_diffs = []
        # TODO: Clean this up
        for order in range(-self.order, self.order + 1):
            if order == 0:
                continue
            if order < 0:
                name = self.name + "_msb{}".format(-order)
            else:
                name = self.name + "_psb{}".format(order)
            self.frequency_diffs.append(Frequency(name, order * self.f, order))
        for freq in model.frequencies.values():
            # Only modulate 0th-order fields
            # TODO: is this the desired behaviour?
            if freq.order != 0:
                continue
            for order in range(-self.order, self.order + 1):
                if order == 0:
                    continue
                if order < 0:
                    name = self.name + "_{}_msb{}".format(freq.name, -order)
                else:
                    name = self.name + "_{}_psb{}".format(freq.name, order)
                f = freq.f + order * self.f
                self.frequencies.append(Frequency(name, f, np.abs(order)))

        for f in self.frequencies:
            model.add(f)

    def _onAdd(self, model):
        self.updateFrequencies(model)

    @property
    def f(self): return self.__f
    @f.setter
    def f(self, value):
        self.__f = float(value)
        self.updateFrequencies()

    @property
    def order(self): return self.__order
    @order.setter
    def order(self, value):
        self.__order = float(value)
        self.updateFrequencies()

    @property
    def phase(self): return self.__phase
    @phase.setter
    def phase(self, value): self.__phase = value

    def _initBuild(self, M):
        # super initBuild does some important stuff
        # so make sure we call it when overriding
        super()._initBuild(M)

        self.frequency_couplings = []
        # Get a list of all frequency pairs that this modulator couples
        for f_in in self._model.frequencies.values():
            for f_out in self._model.frequencies.values():
                df = f_out.f - f_in.f
                # Only modulate 0th-order fields
                # TODO: is this the desired behaviour?
                #if f_in.order != 0:
                #    continue
                for freq in self.frequency_diffs:
                    if df == freq.f:
                        self.frequency_couplings.append((f_in, f_out, freq.order))

        # And the same for each frequency coupling
        for f_in, f_out, _ in self.frequency_couplings:
            for name in self._registeredConnections:
                nio = self._registeredConnections[name] # (input, output)

                f_in_idx = list(self._model.frequencies.values()).index(f_in)
                f_out_idx = list(self._model.frequencies.values()).index(f_out)
                idx = nio[0].findex(f_in_idx)
                odx = nio[1].findex(f_out_idx)

                getattr(self, "_" + name).append(SubMatrixView(M, idx, odx,
                    "{}__{}__{}__{}".format(self.name, name, f_in_idx, f_out_idx)))

    def _fillMatrix(self, M):
        I = np.eye(len(self._model.homs), dtype=np.complex128)

        # TODO: Check these equations
        for freq in range(len(self._model.frequencies)):
            if self.mod_type == "am":
                self._a12[freq][:] = 1 - self.midx / 2 * I
                self._a21[freq][:] = 1 - self.midx / 2 * I
            elif self.mod_type == "pm":
                self._a12[freq][:] = 1 - (self.midx / 2)**2 * I
                self._a21[freq][:] = 1 - (self.midx / 2)**2 * I

        # TODO: Check these (negative orders?)
        for freq, coupling in enumerate(self.frequency_couplings):
            idx = freq + len(self._model.frequencies)
            order = coupling[2]
            if self.mod_type == "am":
                self._a12[idx][:] = self.midx / 4 * I
                self._a21[idx][:] = self.midx / 4 * I
            elif self.mod_type == "pm":
                factor = jn(order, self.midx)
                self._a12[idx][:] = 1j**order * factor * I
                self._a21[idx][:] = 1j**order * factor * I
