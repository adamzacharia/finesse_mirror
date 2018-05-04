import networkx as nx
import weakref

from copy import copy
from .beamtrace import BeamTrace
from .CMatrix import KLUMatrix
from .components import Component, Space, FrequencyGenerator
from .freeze import canFreeze, Freezable
from .utilities import check_name
from collections import OrderedDict

@canFreeze
class Frequency(object):
    def __init__(self, name, f=0, order=0, index=None):
        self._unfreeze()
        self.__name = check_name(name)
        self.__f = f
        self.__order = order
        self.__index = index
        self.__isTuned = False
        self._freeze()

    @property
    def name(self): return self.__name

    @property
    def index(self): return self.__index

    @property
    def f(self): return self.__f

    @property
    def order(self): return self.__order

        


@canFreeze
class Model(object):
    """
    Simulation class for handling and executing configuration models.

    .. note::
        The module :mod:`pickle` **cannot** be used on this class.
    """

    def __init__(self):
        self.__network = nx.DiGraph()
        self.__components = OrderedDict()
        self.__frequencies = OrderedDict()
        self.__homs = []
        self._M  = KLUMatrix("Carrier")
        self.__spaces = Freezable()

        # ratio of epsilon_0/c, used in converting
        # between power and optical fields. Typically
        # use just renormalise and use 1, putting 
        # optical fields in units of sqrt{W}
        self._EPSILON0_C = 1
        
        self._clight = 299792458

        self._freeze()


    @property
    def network(self):
        return self.__network

    @property
    def homs(self):
        return self.__homs

    @property
    def Nhoms(self):
        return len(self.__homs)

    @property
    def frequencies(self):
        return self.__frequencies

    @property
    def spaces(self):
        return self.__spaces

    def remove(self, obj):
        """Removes an object from the model.

        Parameters
        ----------
        obj : finesse.components.Frequency, finesse.components.Component
            The object to remove from the model.

        Raises
        ------
        Exception
            If the matrix has already been built or there is no component
            with the given name in the model.
        """
        if isinstance(obj, Component):
            if nx.is_frozen(self.__network):
                raise Exception("Matrix has been built")

            if obj.name not in self.__components:
                raise Exception(
                    "Component with name {} not in this model".format(obj.name)
                )

            del (self.__components[obj])


    def add(self, obj):
        """Adds an object to the model - this can be a
        `finesse.components.Component` sub-class instance.

        Parameters
        ----------
        obj : finesse.components.Frequency, finesse.components.Component
            The object to add to the model.

        Raises
        ------
        Exception
            If the matrix has already been built, the component has already
            been added to the model or `obj` is not of a valid type.
        """
        if isinstance(obj, Component):
            if nx.is_frozen(self.__network):
                raise Exception("Matrix has been built")

            if obj._model == self:
                raise Exception(
                    "Component {} already thinks it is attached to this model".format(
                        obj.name
                    )
                )

            if obj.name in self.__components:
                raise Exception(
                    "Component with name {} already added to this model".format(
                        obj.name
                    )
                )

            for _ in obj._registered_nodes.values():
                self.__add_node(_)

            for _ in obj._registered_connections:
                From, To = obj._registered_connections[_]

                self.__add_connection(_, From, To, obj)

            self.__components[obj] = len(self.__components)

            if hasattr(obj, "_on_add"):
                obj._on_add(self)

            # Tell component to associate itself with this model
            obj._set_model(self)

            self._unfreeze()

            if hasattr(self, obj.name):
                raise Exception(
                    "Not a valid component name. An attribute called {} already exists for the Model".format(
                        obj.name
                    )
                )

            setattr(self, obj.name, obj)

            self._freeze()

        elif isinstance(obj, Space):
            if nx.is_frozen(self.__network):
                raise Exception("Matrix has been built")

            if obj._model == self:
                raise Exception(
                    "Component {} already thinks it is attached to this model".format(
                        obj.name
                    )
                )

            # Tell component to associate itself with this model
            obj._set_model(self)

            for _ in obj._registered_connections:
                From, To = obj._registered_connections[_]
                self.__add_connection(_, From, To, obj)

            self.__spaces._unfreeze()

            if hasattr(self, obj.name):
                raise Exception("Space name {} already added".format(obj.name))

            setattr(self.__spaces, obj.name, obj)
            self.__spaces._freeze()

        else:
            raise Exception("Could not add object {}".format(str(obj)))

    def __add_node(self, node):
        if nx.is_frozen(self.__network):
            raise Exception("Matrix has been built")

        if not self.network.has_node(node):
            self.network.add_node(node)
        else:
            raise Exception("Node {} already added".format(node))

    def __add_connection(self, name, From, To, owner):
        if nx.is_frozen(self.__network):
            raise Exception("Matrix has been built")

        for _ in [From, To]:
            if not self.network.has_node(_):
                raise Exception("Node {} hasn't been added".format(_))

        self.network.add_edge(From, To, name=name, owner=weakref.ref(owner), length=1)


    def update_frequencies(self):
        """Iterate through all components, adding frequencies to the model as
        necessary and informing the components.
        """
        # Iterate through sources first, then modulators
        # TODO: store these in lists when added, a la Finesse 2?
        for comp in self.__components:
            if not isinstance(comp, FrequencyGenerator):
                continue

            freqs = comp._registered_frequencies()
            for name, (freq, order) in freqs.items():
                if order != 0:
                    continue
                # this is a source
                # need to do more here and check
                f = Frequency(name, f=freq, order=0, index=len(self.__frequencies))
                comp._on_response(name, True, weakref.ref(f))

                self.__frequencies[name] = f

        for comp in self.__components:
            if not isinstance(comp, FrequencyGenerator):
                continue

            freqs = comp._registered_frequencies()
            for name, (freq, order) in freqs.items():
                if order < 1:
                    continue
                # this is a modulation
                # TODO: probably get rid of copy, as mentioned above
                for carrier in copy(self.__frequencies).values():
                    if carrier.order > 0:
                        continue
                    fname = carrier.name + "_" + comp.name + "_psb" + str(order)
                    f = Frequency(fname,
                            f=carrier.f + freq,
                            order=order,
                            index=len(self.__frequencies)
                        )
                    comp._on_response(name, True, weakref.ref(f))
                    self.__frequencies[fname] = f

                    fname = carrier.name + "_" + comp.name + "_msb" + str(order)
                    f = Frequency(fname,
                            f=carrier.f - freq,
                            order=order,
                            index=len(self.__frequencies)
                        )
                    comp._on_response(name, True, weakref.ref(f))
                    self.__frequencies[fname] = f


    def connect(self, compA, portA, compB, portB, name=None, L=0, nr=1):
        """
        Connects two components via their nodes using the specified ports. This
        method adds a ``finesse.components.Space`` instance with the specified
        properties between the two components.

        Parameters
        ----------
        compA : finesse.components.Component
            First component to connect (source).

        portA : int
            Index of `compA` port to connect from.

        compB : finesse.components.Component
            Second component to connect (target).

        portB : int
            Index of `compB` port to connect to.

        name : str
            Name of newly created ``finesse.components.Space`` instance.

        L : float
            Length of newly created ``finesse.components.Space`` instance.

        nr : float
            Index of refraction of newly created ``finesse.components.Space`` instance.

        Raises
        ------
        Exception
            If matrix has already been built, either of `compA` or `compB` are not
            present in the model, either of `portA` or `portB` are already connected
            or either of `portA` or `portB` are not valid options at the specified
            component(s).
        """
        if nx.is_frozen(self.__network):
            raise Exception("Matrix has already been built, you must finish the simulation before altering its layout.")

        for comp, port in [(compA, portA), (compB, portB)]:
            if comp not in self.__components:
                raise Exception("Component {} is not in this model".format(comp))

            if comp.is_connected(port):
                raise Exception("Port {} is already connected at {}".format(port, comp))

            if port not in comp.ports:
                raise Exception("Port {} is not a valid option at component {} (Available: {})".format(port, comp, comp.ports))

        s = Space(compA, portA, compB, portB, name=name, L=L, nr=nr)

        self.add(s)

    def num_equations(self):
        r"""
        Returns the number of equations the configuration consists of, given by,

        .. math::
            n_{\mathrm{eq}} = n_{\mathrm{nodes}} n_{\mathrm{freq}} n_{\mathrm{HOM}},

        where :math:`n_{\mathrm{nodes}}` is the number of nodes in the network,
        :math:`n_{\mathrm{freq}}` is the number of frequencies and
        :math:`n_{\mathrm{HOM}}` is the number of higher-order modes.

        Returns
        -------
        int
            The number of equations describing the system.
        """
        return len(self.network.nodes) * len(self.__frequencies) * len(self.__homs)

    def print_matrix(self):
        # if not self._M.numEquations:
        #    raise Exception("Matrix has not been built yet")

        self._M.print_matrix()

    def plot_graph(self):
        import matplotlib.pyplot as plt

        pos = nx.spring_layout(self.network, weight="length")
        nx.draw(self.network, pos)
        plt.show()

    def build(self):
        if nx.is_frozen(self.network):
            raise Exception("Model has already been built")

        nx.freeze(self.network)

        self.update_frequencies()

        Nf = len(self.__frequencies)
        Nhom = len(self.__homs)

        assert(Nf > 0)
        assert(Nhom > 0)

        for i, n in enumerate(self.network.nodes):
            n._setup(i, Nf, Nhom)

            # Add in the diagonal elements of the matrix
            for freq in range(Nf):
                self._M.add_diagonal_submatrix(n.findex(freq), n.findex(freq), u"I")

        _done = {}

        for owner in nx.get_edge_attributes(self.__network, "owner").values():
            if owner not in _done:
                owner()._init_build(self._M)
                _done[owner] = True

        self._M.construct(Nhom)

        _done = {}

        for owner in nx.get_edge_attributes(self.__network, "owner").values():
            if owner not in _done:
                owner()._fill_matrix(self._M)
                _done[owner] = True

        self._M.factor()

    def step(self):
        if not nx.is_frozen(self.network):
            raise Exception("Model has not been built")

        self._M.clear_rhs()

        for comp in self.__components:
            if hasattr(comp, "_fill_rhs"):
                comp._fill_rhs()

        # As we put -1 on diagonals we actually solve the negative
        # of the system, so inverse that here...
        return -1 * self._M.solve()

    def sub_model(self, from_node, to_node):
        if not self.__network.has_node(from_node):
            raise ValueError("Node {} is not in the model.".format(from_node))

        if not self.__network.has_node(to_node):
            raise ValueError("Node {} is not in the model.".format(to_node))

        nodes_between_set = {
            node
            for path in nx.all_simple_paths(
                self.__network, source=from_node, target=to_node
            )
            for node in path
        }
        return self.__network.subgraph(nodes_between_set)

    def beam_trace(self, q_in, from_node, to_node, direction="x"):
        # TODO: implement function to get the nodes and components
        # in the model between from_node and to_node - may be able
        # to do this simply using self.__network
        # TODO: create file for ABCD matrix computations or use
        # existing pykat file for now
        from pykat.optics.ABCD import apply

        paths_between_gen = nx.all_simple_paths(self.__network, from_node, to_node)
        comps_between_set = {
            node.component for path in paths_between_gen for node in path
        }
        # FIXME: this only gets the name of one node at a time, but we need
        # pairs of nodes (from, to) representing direction of beam at each
        # component
        nodes_between_set = {node.name for path in paths_between_gen for node in path}
        qs = [q_in]
        L = 0.0
        gouy = 0.0  # accumulated Gouy phase from previous
        gouy_ref = None  # Gouy phase acculumates from this reference value
        _gouys = [0.0]  # array of Gouy phases over a space
        data = OrderedDict()
        data["components"] = []
        data["nodes"] = []
        # TODO: populate data dictionary with beam parameters
        # and accumulated gouy phases at each node, use loop
        # style below where comps, nodes are the lists of
        # components and nodes between from_node, to_node
        # for comp, (n1, n2) in zip(comps, nodes):
        #    Mabcd = comp.ABCD(n1, n2, direction=direction)
        trace = BeamTrace()  # constructs an empty BeamTrace object
        trace.data = data
        trace.q_in = q_in
        return trace
