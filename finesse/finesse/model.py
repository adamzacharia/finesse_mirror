"""
A sub-module containing the configuration container
class :class:`.Model` which is used for building
and manipulating interferometer systems.
"""

import networkx as nx
import numpy as np
import warnings
import weakref

from copy import copy
from collections import Iterable
from collections import OrderedDict

from .beamtrace import BeamTrace
from .CMatrix import KLUMatrix, SubMatrixView
from .components import Connector, Space, FrequencyGenerator, Cavity
from .detectors import Detector
from .element import ModelElement
from .exceptions import NodeException
from .freeze import canFreeze, Freezable
from .utilities import check_name, apply_ABCD, pairwise


@canFreeze
class Frequency(object):
    """An object representation of a frequency "bin" with
    a specific index and value.
    """
    def __init__(self, name, f=0, order=0, index=None, carrier=None):
        """Constructs a new instance of `Frequency` with the
        specified values.

        Parameters
        ----------
        name : str
            Name of the frequency.

        f : float, optional
            The frequency offset value [in Hz] from the default
            frequency value, defaults to zero offset.

        order : int, optional
            The order of the frequency, defaults to zero.

        index : int, optional
            Index of the frequency, defaults to `None`.
        """
        self._unfreeze()
        self.__name = check_name(name)
        self.__f = f
        self.__order = order
        self.__index = index
        self.__isTuned = False
        self.__carrier = weakref.ref(carrier) if carrier is not None else None
        self._freeze()

    def __repr__(self):
        return "<'{}' @ {} ({})>".format(self.name, hex(id(self)), self.__class__.__name__)

    @property
    def carrier(self): return self.__carrier() if self.__carrier is not None else None
    
    @property
    def name(self):
        """Name of the frequency object.

        :getter: Returns the name of the frequency (read-only).
        """
        return self.__name

    @property
    def index(self):
        """Index of the frequency object.

        :getter: Returns the frequency object index (read-only).
        """
        return self.__index

    @property
    def f(self):
        """Frequency-offset value of the frequency object.

        :getter: Returns the frequency-offset value (read-only).
        """
        return self.__f

    @property
    def order(self):
        """Order of the frequency object.

        :getter: Returns the order of the frequency (read-only).
        """
        return self.__order


@canFreeze
class Simulation(object):
    """
    Simulation class for executing configuration models.

    The `Simulation` class uses the :class:`.Model` to build
    and fill the sparse matrix and is used as a reference for
    detectors to compute outputs to return to the user.

    .. note::
        Instances of this class **cannot** be copied, they are generated
        from and operate on a :class:`.Model` object in a particular
        built state.

    .. note::
        The module :mod:`pickle` **cannot** be used on instances of this class.
    """
    def __init__(self, model, name, is_audio=False):
        self.__model       = model
        self.__name        = check_name(name)
        self.__M           = None
        self._to_update    = []
        self.__audio_freq  = bool(is_audio)         

    @property
    def is_audio(self): return self.__audio_freq

    @property
    def model(self): return self.__model

    @property
    def nodes(self): return self.__nodes

    @property
    def homs(self): return self.__HOMs

    @property
    def frequencies(self): return self.__frequencies

    @property
    def name(self): return self.__name

    @property
    def M(self):
        """
        This returns a weak reference to the underlying Matrix object.
        References to the Matrix should not be kept.

        Returns
        -------
        weakref : CMatrix
        """
        return weakref.ref(self.__M)

    @property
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

    def nindex(self, node):
        """
        Returns simulation unique index of this node. The index states where in the
        interferometer matrix this node appears.

        Parameters
        ----------
        node : :class:`.Node`
            Node object to get the index of.

        Returns
        -------
        index : int
            Index of the `node`.
        """
        return self.__node_info[node][0]

    def findex(self, node, freq):
        """
        Returns simulation unique index for a given frequency at this node.

        Parameters
        ----------
        node : :class:`.Node`
            Node object to get the index of.
        freq : int
            Frequency index.

        Returns
        -------
        index : int
            Index of the `node` for a given frequency.
        """
        return self.nindex(node) * len(self.frequencies) + freq

    def field(self, node, freq, hom=0):
        """
        Returns simulation unique index of a field at a particular frequency
        index at this node.

        Parameters
        ----------
        node : :class:`.Node`
            Node object to get the index of.
        freq : int
            Frequency index.
        hom : int, optional
            Higher Order Mode index, defaults to zero.
        """
        return self.nindex(node) * (len(self.frequencies) * len(self.homs)) + freq * len(self.homs) + hom

    def __getitem__(self, key):
        """
        Returns a dictionary of all the submatrices an element has requested
        for different connections it needs. The key is:

            (element, connection_name, ifreq, ofreq)

        element : finesse.component.Connector
            Is the object reference that created the requests
        connection_name : str
            String name given to the connection
        ifreq : finesse.Frequency
            Incoming frequency
        ofreq : finesse.Frequency
            Outgoing frequency

        Returns
        -------
        dict
        """
        return self.__submatrices[key]

    def fill(self, fill_all=True):
        """
        """
        if fill_all:
            todo = self.__edges
        else:
            todo = self._to_update

        for owner in todo:
            owner._fill_matrix(self)

    def fill_rhs(self, carriers=None):
        for fn in self.__fill_rhs:
            fn(self)

    def __enter__(self):
        """
        When entered the Simulation object will create the matrix to be used in
        the simulation.

        This is where the matrix gets allocated and constructed. It will expect
        that the model structure does not change after this until it has been
        exited.
        """
        self.__M           = KLUMatrix(self.name)
        self.__HOMs        = self.model.homs
        self.__components  = self.model.components
        self.__detectors   = self.model.detectors
        self.__nodes       = self.model.network.nodes
        self.__submatrices = OrderedDict()
        self.__node_info   = OrderedDict()

        # Make sure we have all the right frequencies before we build everything
        # TODO: This should be here but it creates new frequency objects and replaces
        # those before it even though it's the "same" frequency bin.
        # self.model.update_frequencies()
        
        # If making an audio matrix we make the upper and lower 
        # around each of the frequencies in the model
        if not self.is_audio:
            self.__frequencies = self.model.frequencies
        else:
            self.__frequencies = OrderedDict()
            
            N = 0
            
            for freq in self.model.frequencies.values():
                upper = Frequency(freq.name+"_u", f=freq, order=1,  index=N,   carrier=freq)
                lower = Frequency(freq.name+"_l", f=freq, order=-1, index=N+1, carrier=freq)
                self.__frequencies[upper.name] = upper
                self.__frequencies[lower.name] = lower
                N += 2
        
        Nf   = len(self.__frequencies)
        Nhom = len(self.__HOMs)

        for i, n in enumerate(self.nodes):
            self.__node_info[n] = (i, Nf, Nhom)

            # Add in the diagonal elements of the matrix
            for freq in range(Nf):
                self.M().add_diagonal_submatrix(self.findex(n, freq), self.findex(n, freq), u"I")

        _done = {}

        # Store all the edges we'll need to loop over and call fill on
        self.__edges = []
        # use set for unique edges
        for el in set(nx.get_edge_attributes(self.model.network, "owner").values()):
            self.__edges.append(el())

        # Store all the elements that might fill the RHS
        self.__fill_rhs = []

        for el in self.__components:
            if hasattr(el, "_fill_rhs"):
                self.__fill_rhs.append(el._fill_rhs)

            if hasattr(el, "_on_build"):
                el._on_build(self)

        # Loop over every edge in the network which represents a bunch of connections
        # between frequencies and HOMs between two nodes
        for owner in self.__edges:

            if owner not in _done:
                couples_f = isinstance(owner, FrequencyGenerator)

                # For each connection this element wants...
                for name in owner._registered_connections:
                    for i, ifreq in enumerate(self.frequencies.values()):
                        for j, ofreq in enumerate(self.frequencies.values()):
                            # For each input and output frequency check if our element wants to
                            # couple them at this
                            if couples_f and not owner._couples_frequency(name, ifreq, ofreq):
                                continue
                            elif not couples_f and ifreq != ofreq:
                                # If it doesn't couple frequencies and the frequencies are
                                # different then ignore
                                continue

                            nio = owner._registered_connections[name] # (input, output)

                            # Get simulation unique indices for submatrix position
                            idx = self.findex(nio[0], i)
                            odx = self.findex(nio[1], j)

                            key = (owner, name, ifreq, ofreq)
                            smname = "{}__{}__{}__{}".format(owner.name, name, ifreq.name, ofreq.name)

                            # Then we get a view of the underlying matrix which
                            # we set the values with. Store one for each frequency
                            self.__submatrices[key] = SubMatrixView(self.M(), idx, odx, smname)

                _done[owner] = True
        
        self.M().construct(Nhom)
        self.M().factor()

        return self

    def __exit__(self, type_, value, traceback):
        self.__M           = None
        self.__submatrices = None

    def print_matrix(self):
        self.__M.print_matrix()

    def solve(self):
        if not nx.is_frozen(self.model.network):
            raise Exception("Model has not been built")

        # As we put -1 on diagonals we actually solve the negative
        # of the system, so inverse that here...
        self.out = self.M().solve()

    def run(self, carriers=None):
        """
        Takes the following steps to compute an output:
         * Clears the RHS vector
         * Fills the matrix
         * Fills the RHS vector
         * Solves
         * Fills the detector output list

        Result is saved in Simulation.out property.

        Parameters
        ----------
        carriers : :class:`Simulation`
            If running an audio sideband simulation then the carrier fields
            must be supplied.
        
        Returns
        -------
        np.array : length, num_equations
            Returns the solved RHS vector
        """
        if not nx.is_frozen(self.model.network):
            raise Exception("Model has not been built")

        self.M().clear_rhs()
        self.fill(fill_all=True)
        self.fill_rhs(carriers)
        self.M().refactor()

        # -1 here because we compute the negative of the interferometer matrix.
        # Why? Because the -1 sign only gets applied once along the diagonal rather
        # than for every non-diagonal element. Which means equations are written
        # as they are in math.
        self.out = -1*self.M().solve()
        self.detector_out = {}
        
        for detector in self.__detectors:
            self.detector_out[detector.name] = detector.get_output(self)
            
        return self.out

    def __copy__(self):
        raise Exception("Simulation objects can not be copied")

    def __deepcopy__(self, memo):
        raise Exception("Simulation objects can not be deepcopied")


@canFreeze
class Model(object):
    """
    Optical configuration class for handling models of interferometers.

    This class stores the interferometer configuration as a directed
    graph and contains methods to interface with this data structure.

    .. note::
        The module :mod:`pickle` **cannot** be used on instances of this class.
    """
    def __init__(self):
        """Constructs a new, empty `Model` instance."""
        self.__network = nx.DiGraph()
        self.__cavities = OrderedDict()
        self.__components = OrderedDict()
        self.__detectors = OrderedDict()
        self.__frequencies = OrderedDict()
        self.__homs = []
        self.__spaces = Freezable()
        self.__fsig = None
        
        # ratio of epsilon_0/c, used in converting
        # between power and optical fields. Typically
        # use just renormalise and use 1, putting
        # optical fields in units of sqrt{W}
        self._EPSILON0_C = 1
        self._CLIGHT     = 299792458

        self._freeze()

    @property
    def network(self):
        """The directed graph object containing the optical
        configuration as a :class:`networkx.DiGraph` instance.

        The `network` stores :class:`.Node` instances as nodes and
        :class:`.Space` instances as edges, where the former has
        access to its associated component via :attr:`.Node.component`.

        :getter: Returns the directed graph object containing the configuration
                 (read-only).
        """
        return self.__network

    @property
    def homs(self):
        """A list of higher-order modes (HOMs) included in the model.

        :getter: Returns a list of the HOMs in the model (read-only).
        """
        return self.__homs

    @property
    def Nhoms(self):
        """Number of higher-order modes (HOMs) included in the model.

        :getter: Returns the number of HOMs in the model (read-only).
        """
        return len(self.__homs)

    @property
    def frequencies(self):
        """The frequencies stored in the model as a :class:`collections.OrderedDict`
        instance.

        :getter: Returns an ordered dictionary of the model frequencies (read-only).
        """
        return self.__frequencies

    @property
    def spaces(self):
        """The spaces stored in the model as a :class:`collections.OrderedDict`
        instance.

        :getter: Returns an ordered dictionary of the spaces in the model (read-only).
        """
        return self.__spaces

    @property
    def components(self):
        """The components stored in the model as a tuple object.

        :getter: Returns a tuple of the components in the model (read-only).
        """
        return tuple(self.__components.keys())

    @property
    def detectors(self):
        """The detectors stored in the model as a tuple object.

        :getter: Returns a tuple of the detectors in the model (read-only).
        """
        return tuple(self.__detectors.keys())

    @property
    def cavities(self):
        """The cavities stored in the model as a tuple object.

        :getter: Returns a tuple of the cavities in the model (read-only).
        """
        return tuple(self.__detectors.keys())

    @property
    def is_built(self):
        """
        Flag indicating whether the model has been built.

        When this evaluates to `True`, the structure of the underlying matrix
        should not be changed.

        Returns
        -------
        bool
            `True` if the model has been built, `False` otherwise.
        """
        return nx.is_frozen(self.network)

    @property
    def fsig(self): return self.__fsig
    
    @fsig.setter
    def fsig(self, value): self.__fsig = value

    def remove(self, obj):
        """Removes an object from the model.

        Parameters
        ----------
        obj : :class:`.Frequency` or sub-class of :class:`.ModelElement`
            The object to remove from the model.

        Raises
        ------
        Exception
            If the matrix has already been built or there is no component
            with the given name in the model.
        """
        if isinstance(obj, ModelElement):
            if self.is_built:
                raise Exception("Matrix has been built")

            if obj.name in self.__components:
                del (self.__components[obj])
            elif obj.name in self.detectors:
                del (self.__detectors[obj])
            elif obj.name in self.__cavities:
                del (self.__cavities[obj])
            else:
                raise Exception(
                    "Element with name {} not in this model".format(obj.name)
                )

    def add(self, obj):
        """Adds an element (or sequence of elements) to the model - these can be
        :class:`.ModelElement` sub-class instances.

        When the object is added, an attribute defined by `obj.name` is set within
        the model allowing access to the object just added via `model.obj_name` where
        `obj_name = obj.name`.

        Parameters
        ----------
        obj : Sub-class of :class:`.ModelElement` (or sequence of)
            The object(s) to add to the model.

        Raises
        ------
        Exception
            If the matrix has already been built, the component has already
            been added to the model or `obj` is not of a valid type.
        """
        if isinstance(obj, Iterable):
            for o in obj:
                self.add(o)
            return
        if self.is_built:
            raise Exception("Matrix has been built")
        if obj._model == self:
            raise Exception(
                "Element {} already thinks it is attached to this model".format(
                    obj.name
                )
            )
        if isinstance(obj, Space):
            # Tell component to associate itself with this model
            if obj._model is None:
                obj._set_model(self)
            else:
                obj._reset_model(self)

            for _ in obj._registered_connections:
                From, To = obj._registered_connections[_]
                self.__add_connection(_, From, To, obj)

            self.__spaces._unfreeze()

            if hasattr(self.__spaces, obj.name):
                raise Exception("Space name {} already added".format(obj.name))

            setattr(self.__spaces, obj.name, obj)

            # TODO: we could add setattr(self, obj.name, obj)
            # here too so that user can access a space instance
            # via the name they gave it in Model.connect

            self.__spaces._freeze()

        elif isinstance(obj, Detector):
            # Tell component to associate itself with this model
            if obj.name in self.__detectors:
                raise Exception(
                    "Element with name {} already added to this model".format(
                        obj.name
                    )
                )
            self.__detectors[obj] = len(self.__detectors)

            # Tell component to associate itself with this model
            if obj._model is None:
                obj._set_model(self)
            else:
                obj._reset_model(self)

            self._unfreeze()

            if hasattr(self, obj.name):
                raise Exception(
                    "Not a valid component name. An attribute called {} already exists for the Model".format(
                        obj.name
                    )
                )

            setattr(self, obj.name, obj)

            self._freeze()

        elif isinstance(obj, Cavity):
            if obj.name in self.__cavities:
                raise Exception(
                    "Cavity with name {} already added to this model".format(
                        obj.name
                    )
                )

            self.__cavities[obj] = len(self.__cavities)
            if obj._model is None:
                obj._set_model(self)
            else:
                obj._reset_model(self)
            # if model trace not yet performed, skip trying to do a trace on the
            # cavity itself as previous q values required for the trace are not
            # yet computed
            if obj.source.q is not None:
                obj.update(do_beam_trace=True)
            else:
                obj.update(do_beam_trace=False)

            self._unfreeze()
            if hasattr(self, obj.name):
                raise Exception(
                    "Not a valid cavity name. An attribute called {} already exists for the Model".format(
                        obj.name
                    )
                )
            setattr(self, obj.name, obj)
            self._freeze()

        elif isinstance(obj, ModelElement):
            if obj.name in self.__components:
                raise Exception(
                    "Element with name {} already added to this model".format(
                        obj.name
                    )
                )

            for _ in obj._registered_nodes.values():
                self.__add_node(_, obj)

            for _ in obj._registered_connections:
                From, To = obj._registered_connections[_]

                self.__add_connection(_, From, To, obj)

            self.__components[obj] = len(self.__components)

            # Tell component to associate itself with this model
            if obj._model is None:
                obj._set_model(self)
            else:
                obj._reset_model(self)

            if hasattr(obj, "_on_add"):
                obj._on_add(self)

            self._unfreeze()

            if hasattr(self, obj.name):
                raise Exception(
                    "Not a valid component name. An attribute called {} already exists for the Model".format(
                        obj.name
                    )
                )

            setattr(self, obj.name, obj)

            self._freeze()

        else:
            raise Exception("Could not add object {}".format(str(obj)))

    def __add_node(self, node, owner):
        if self.is_built:
            raise Exception("Matrix has been built")

        if not self.network.has_node(node):
            self.network.add_node(node, owner=weakref.ref(owner))
        else:
            raise Exception("Node {} already added".format(node))

    def __add_connection(self, name, From, To, owner):
        if self.is_built:
            raise Exception("Matrix has been built")

        for _ in [From, To]:
            if not self.network.has_node(_):
                raise Exception("Node {} hasn't been added".format(_))

        self.network.add_edge(From, To, name=name, owner=weakref.ref(owner), length=1)

    # TODO: add overloaded + operator to perform a merge between two model instances
    # returning a third instance which is the merged object - but should not invalidate
    # the two objects being merged.
    def merge(self, other, from_comp, from_port, to_comp, to_port, name=None, L=0, nr=1):
        """Merges the model `other` with this model using a connection
        at the specified ports.

        .. note::

            Upon completion of this method call the `Model` instance `other` will
            be invalidated. All components and nodes within `other` will be associated
            with **only** this model.

        Parameters
        ----------
        other : :class:`.Model`
            A model configuration to merge into this model instance.

        from_comp : Sub-class of :class:`.Connector`
            The component to start a connection from.

        from_port : int
            Port of `from_comp` to initiate the connection from.

        to_comp : Sub-class of :class:`.Connector`
            The component to bridge the connection to.

        to_port : int
            Port of `to_comp` to bridge the connection to.

        name : str
            Name of connecting :class:`.Space` instance.

        L : float
            Length of the connecting space.

        nr : float
            Index of refraction of the connecting space.
        """
        self._unfreeze()
        self.__homs += other.homs

        # combine components/detectors
        for node in list(other.network.nodes):
            try: self.add(node.component)
            except Exception: continue
        # combine spaces
        for edge in list(other.network.edges):
            try: self.add(edge.attached_space)
            except Exception: continue

        # combine cavities
        for cav in other.cavities:
            self.add(cav)

        self.__network = nx.compose(self.__network, other.network)

        self.connect(from_comp, from_port, to_comp, to_port, name=name, L=L, nr=nr)
        self._freeze()

    def update_frequencies(self):
        """Iterate through all components, adding frequencies to the model as
        necessary and informing the components.
        """

        #if self.is_built:
            # If the network is frozen
            # warnings.warn("Check that this is working...")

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

    def chain(self, *args):
        """
        Utility function for connecting multiple connectable objects in
        a sequential list together. Between each item the connection details
        can be specfied. This function also adds the elements to the model.

        TODO: No logic on what to do at beamsplitters or anything yet...

        Examples
        --------
        Make a quick 1m cavity::

            l1, m1, m2 = ifo.chain(Laser('l1'),
                                   Mirror('m1'),
                                   1,
                                   Mirror('m2'))

        Or more specific about connection parameters::

            ifo.chain(Laser('l1'),
                      Mirror('AR'),
                      {'L':1e-2, 'nr':1.45},
                      Mirror('HR'))

        Returns
        -------
        tuple
            A tuple containing the objects added.
        """
        import numbers

        connectors = []
        connections = []
        was_prev_connector = None

        for item in args:
            if isinstance(item, Connector):
                if was_prev_connector:
                    connections.append({})

                connectors.append(item)
                was_prev_connector = True
                self.add(item)
            elif isinstance(item, numbers.Number):
                connections.append({'L':item})
                was_prev_connector = False
            else:
                connections.append(item)
                was_prev_connector = False

        for (a, b), conn in zip(pairwise(connectors), connections):
            # TODO: check only optical nodes
            if len(a.nodes) == 2:
                self.connect(a, 1, b, 1, **conn)
            elif len(a.nodes) == 4:
                self.connect(a, 2, b, 1, **conn)
            elif len(a.nodes) == 8:
                self.connect(a, 2, b, 1, **conn)
            else:
                raise Exception((a, len(a.nodes)))

        return connectors

    def connect(self, compA, portA, compB, portB, name=None, L=0, nr=1):
        """
        Connects two elements via their nodes using the specified ports. This
        method adds a ``finesse.components.Space`` instance with the specified
        properties between the two.

        The element should inherit from the Connector class so that it
        specifies the necessary interface for requesting and getting
        information about its nodes.

        Parameters
        ----------
        compA : :class:`.Connector`
            First component to connect (source).

        portA : int
            Index of `compA` port to connect from.

        compB : :class:`.Connector`
            Second component to connect (target).

        portB : int
            Index of `compB` port to connect to.

        name : str
            Name of newly created :class:`.Space` instance.

        L : float
            Length of newly created :class:`.Space` instance.

        nr : float
            Index of refraction of newly created :class:`.Space` instance.

        Raises
        ------
        Exception
            If matrix has already been built, either of `compA` or `compB` are not
            present in the model, either of `portA` or `portB` are already connected
            or either of `portA` or `portB` are not valid options at the specified
            component(s).
        """
        if self.is_built:
            raise Exception("Matrix has already been built, you must finish the simulation before altering its layout.")

        for comp, port in [(compA, portA), (compB, portB)]:
            if comp not in self.__components:
                raise Exception("{} is not in this model".format(comp))

            if comp.is_connected(port):
                raise Exception("Port {} is already connected at {}".format(port, comp))

            if port not in comp.ports:
                raise Exception("Port {} is not a valid option at component {} (Available: {})".format(port, comp, comp.ports))

        s = Space(compA, portA, compB, portB, name=name, L=L, nr=nr)

        self.add(s)

    def plot_graph(self):
        """Plots the configuration with nodes positioned using the
        Fruchterman-Reingold force-directed algorithm."""
        import matplotlib.pyplot as plt

        pos = nx.spring_layout(self.network, weight="length")
        nx.draw(self.network, pos)
        plt.show()

    def build(self):
        """
        Builds the Model. This is the first step required to run a
        simulation of the model. At this stage the layout and connections
        of the model must be finalised so that the underlying sparse matrix
        can be allocated and laid out. If this changes the model must be
        rebuilt.

        What this method returns are Simulation objects. These are the
        matrix representation of the model which are used to generate
        numerical outputs. The Simulation and Model objects are linked
        together, changing the Model parameters will result in the
        Simulation objects using the new values when they are solved.

        Returns
        -------
        Carrier, Signal : :class:`.Simulation`, :class:`.Simulation`
            Two Simulation objects can be returned. The signal simulation
            is only returned if the Model is modelling signal or noise
            features.

        Raises
        ------
        Exception
            If the model is in a built state already. It must be destroyed
            first before it can be built again.
        """

        if self.is_built:
            raise Exception("Model has already been built")

        nx.freeze(self.network)

        # TODO: remove this when the update frequencies in Simulation:__enter__ is fixed
        self.update_frequencies()
        
        if self.fsig is not None:
            return Simulation(self, "carrier"), Simulation(self, "signal", True)
        else:
            return Simulation(self, "carrier")

    def __node_exists_check(self, node):
        if not self.__network.has_node(node):
            raise NodeException("Node {} is not in the model".format(node), node)

    def path(self, from_node, to_node):
        """Retrieves an ordered list of the path trace between the
        specified nodes, excluding any spaces.

        Parameters
        ----------
        from_node : :class:`.Node`
            Node to trace from.

        to_node : :class:`.Node`
            Node to trace to.

        Returns
        -------
        out : list
            A list of the nodes and components between `from_node` and `to_node`
            in order.

        Raises
        ------
        e1 : :class:`.NodeException`
            If either of `from_node`, `to_node` are not contained within the model.

        e2 : :obj:`networkx.NetworkXNoPath`
            If no path can be found between `from_node` and `to_node`.
        """
        try:
            self.__node_exists_check(from_node)
            self.__node_exists_check(to_node)
        except NodeException: raise

        try:
            path_between = nx.shortest_path(self.__network, from_node, to_node)
        except nx.exception.NetworkXNoPath: raise
        return [
            (node, node.component)
            for node in path_between
        ]

    def full_path(self, from_node, to_node):
        """Retrieves an ordered list of the path trace betwwen the
        specified nodes, including any spaces.

        The list is formatted as `[(node, to_comp)]` where `to_comp` can be any sub-class
        instance of :class:`.Connector` (including :class:`.Space`) and `node` is an input
        to `to_comp`.

        Parameters
        ----------
        from_node : :class:`.Node`
            Node to trace from.

        to_node : :class:`.Node`
            Node to trace to.

        Returns
        -------
        out : list
            A list of the nodes and components (including spaces) between `from_node`
            and `to_node` in order.

        Raises
        ------
        e1 : :class:`.NodeException`
            If either of `from_node`, `to_node` are not contained within the model.

        e2 : :class:`networkx.NetworkXNoPath`
            If no path can be found between `from_node` and `to_node`.
        """
        from .components import Nothing

        try: nc_between = self.path(from_node, to_node)
        except (NodeException, nx.exception.NetworkXNoPath): raise
        nodes_comps_spaces = []

        trace_end = Nothing('end')
        for node, comp in nc_between:
            if node.is_input:
                nodes_comps_spaces.append((node, comp))
            else:
                attached_space = node.attached_space
                if attached_space is None:
                    nodes_comps_spaces.append((node, trace_end))
                else:
                    nodes_comps_spaces.append((node, attached_space))
        return nodes_comps_spaces

    def ABCD(self, from_node, to_node, direction='x'):
        """Computes the ABCD matrix between two specified nodes.

        Parameters
        ----------
        from_node : :class:`.Node`
            Node to trace from.

        to_node : :class:`.Node`
            Node to trace to.

        direction : str, optional
            Direction of ABCD matrix computation, default is 'x'.

        Returns
        -------
        out : :class:`numpy.matrix`
            The overall ABCD matrix between the two given nodes.
        """
        from functools import reduce
        nc_between = self.path(from_node, to_node)
        size = len(nc_between)
        matrices = np.empty(size, dtype=np.ndarray)
        # iterate over nodes and comps applying ABCD computation to each
        for i, (node, comp) in enumerate(nc_between):
            # FIXME: current result is not correct as it doesn't take
            # round-trips inside cavities into account - need to identify
            # cavities within nc_between and compute round-trip ABCD matrix
            # before continuing onto components outside the cavity
            if i < size - 1 and comp == nc_between[i+1][1]:
                fn = nc_between[i+1][0]
                tn = nc_between[i][0]
                matrices[i] = comp.ABCD(fn, tn, direction=direction)
            else:
                matrices[i] = np.matrix([[1.0, 0.0], [0.0, 1.0]])
        return reduce(np.dot, matrices)

    def sub_model(self, from_node, to_node):
        """Obtains a subgraph of the complete configuration
        graph between the two specified nodes.

        Parameters
        ----------
        from_node : :class:`.Node`
            Node to trace from.

        to_node : :class:`.Node`
            Node to trace to.

        Returns
        -------
        G : ``networkx.graphviews.SubDiGraph``
            A SubGraph view of the subgraph between `from_node` and `to_node`.
        """
        try:
            self.__node_exists_check(from_node)
            self.__node_exists_check(to_node)
        except NodeException: raise

        nodes_between_set = {
            node
            for path in nx.all_simple_paths(
                self.__network, source=from_node, target=to_node
            )
            for node in path
        }
        return self.__network.subgraph(nodes_between_set)

    def _trace_path(self, from_node, to_node, q_in=None, datax=None, datay=None):
        try: path = self.full_path(from_node, to_node)
        except (NodeException, nx.exception.NetworkXNoPath): raise

        final_component = path[-1][1]
        identity = np.matrix([[1.0, 0.0], [0.0, 1.0]])

        if q_in is not None:
            qs_x = [q_in]
            qs_y = [q_in]
            L = 0.0
            gouy_x = 0.0
            gouy_y = 0.0
            _gouys_x = [0.0]
            _gouys_y = [0.0]
            gouy_ref_x = None
            gouy_ref_y = None

            if datax is not None:
                datax['nodes'] = [pair[0] for pair in path]
                datax['components'] = [pair[1] for pair in path]
            if datay is not None:
                datax['nodes'] = [pair[0] for pair in path]
                datax['components'] = [pair[1] for pair in path]

        for i, (curr_node, to_comp) in enumerate(path):
            if to_comp is not final_component:
                next_node = path[i+1][0]
                try:
                    Mabcd_x = to_comp.ABCD(curr_node, next_node, direction='x')
                    Mabcd_y = to_comp.ABCD(curr_node, next_node, direction='y')
                except NodeException:
                    Mabcd_x = copy(identity)
                    Mabcd_y = copy(identity)
            else:
                next_node = curr_node
                Mabcd_x = copy(identity)
                Mabcd_y = copy(identity)

            curr_node_nr = 1.0
            next_node_nr = 1.0
            if not isinstance(to_comp, Space):
                curr_space = curr_node.attached_space
                next_space = next_node.attached_space

                if curr_space is not None: curr_node_nr = curr_space.nr
                if next_space is not None: next_node_nr = next_space.nr
            else:
                curr_node_nr = to_comp.nr
                next_node_nr = to_comp.nr

            if q_in is not None:
                qx_new = apply_ABCD(
                    Mabcd_x, qs_x[-1], curr_node_nr, next_node_nr
                )
                qy_new = apply_ABCD(
                    Mabcd_y, qs_y[-1], curr_node_nr, next_node_nr
                )
            else:
                next_node.qx = apply_ABCD(
                    Mabcd_x, curr_node.qx, curr_node_nr, next_node_nr
                )
                next_node.qy = apply_ABCD(
                    Mabcd_y, curr_node.qy, curr_node_nr, next_node_nr
                )

            if q_in is not None:
                if not Mabcd_x[1, 0]:
                    gouy_x = _gouys_x[-1]
                    gouy_ref_x = None
                if not Mabcd_y[1, 0]:
                    gouy_y = _gouys_y[-1]
                    gouy_ref_y = None

                if isinstance(to_comp, Space):
                    qx = qs_x[-1]
                    qy = qs_y[-1]
                    z = np.linspace(0, to_comp.L, 1000)
                    gx = np.degrees(qx.gouy(z + qx.z))
                    gy = np.degrees(qy.gouy(z + qy.z))

                    if gouy_ref_x is None: gouy_ref_x = gx[0]
                    if gouy_ref_y is None: gouy_ref_y = gy[0]

                    _gouys_x = gouy_x + gx - gouy_ref_x
                    _gouys_y = gouy_y + gy - gouy_ref_y

                    if datax is not None:
                        datax[curr_node] = {'q' : qs_x[-1], 'z' : L, 'gouy' : _gouys_x[0]}
                    if datay is not None:
                        datay[curr_node] = {'q' : qs_y[-1], 'z' : L, 'gouy' : _gouys_y[0]}

                    L += to_comp.L
                else:
                    if datax is not None:
                        datax[curr_node] = {'q' : qs_x[-1], 'L' : L, 'gouy' : _gouys_x[-1]}
                    if datay is not None:
                        datay[curr_node] = {'q' : qs_y[-1], 'L' : L, 'gouy' : _gouys_y[-1]}

                if datax is not None:
                    datax[to_comp] = {
                        'qin' : qs_x[-1],
                        'qout' : qx_new,
                        'z' : L,
                        'gouy' : _gouys_x[-1],
                        'gouy_i' : gouy_x,
                        'gouy_ref' : gouy_ref_x,
                        'is_space': isinstance(to_comp, Space)
                    }
                if datay is not None:
                    datay[to_comp] = {
                        'qin' : qs_y[-1],
                        'qout' : qy_new,
                        'z' : L,
                        'gouy' : _gouys_y[-1],
                        'gouy_i' : gouy_y,
                        'gouy_ref' : gouy_ref_y,
                        'is_space' : isinstance(to_comp, Space)
                    }

                qs_x.append(qx_new)
                qs_y.append(qy_new)

                if isinstance(to_comp, Space):
                    if datax is not None: datax[to_comp]['L'] = to_comp.L
                    if datay is not None: datay[to_comp]['L'] = to_comp.L

        if q_in is not None:
            if datax is not None:
                trace_x = BeamTrace()
                trace_x.data = datax
                trace_x.q_in = q_in
                trace_x.q_out = qx_new
                trace_x.Mabcd = Mabcd_x

            if datay is not None:
                trace_y = BeamTrace()
                trace_y.data = datay
                trace_y.q_in = q_in
                trace_y.q_out = qy_new
                trace_y.Mabcd = Mabcd_y

            if datax is not None and datay is not None:
                return trace_x, trace_y
            if datax is not None: return trace_x
            return trace_y

    def __trace(self, current):
        successors = list(self.__network.successors(current))
        if not successors: return
        for nxt in successors:
            if nxt.q is not None: continue
            self._trace_path(current, nxt)
            self.__trace(nxt)

    def beam_trace(self, cavs=None):
        """Performs a beam trace setting all the q values
        for nodes along the traced path.

        Parameters
        ----------
        cavs : list, optional
            List of cavities to perform contained traces on, overwriting
            q values at nodes performed by the general trace. This can be
            a list of cavity names or cavity objects stored by the model.
        """
        # do default trace -- iterate through all nodes
        # and start with first one with q defined
        is_q_defined = False
        for node in self.__network.nodes:
            if node.q is not None:
                self.__trace(node)
                is_q_defined = True
                break
        if not is_q_defined:
            raise Exception("At least one node in the "
                            "network must have a q value "
                            "defined to perform a trace.")
        # TODO: maybe just perform all cavity traces (on all Cavity
        # instances within self.__cavities) here by default and then
        # the cavs parameter could specify "priority" cavities which
        # take q overwriting precedence over previously written values
        # performed by the general, recursive trace as well as the
        # separate cavity traces above

        # overwrite node qs inside any specified cavities by performing
        # separate, contained traces on these cavities
        if cavs is not None:
            for cav in cavs:
                if isinstance(cav, str):
                    getattr(self, cav)._update_ABCD(set_qs=True)
                elif isinstance(cav, Cavity):
                    try:
                        self.__cavities[cav]
                        cav._trace()
                    except KeyError: raise

    def beam_trace_path(self, q_in, from_node, to_node, direction=None):
        """Finds the nodes and components along the path `from_node`
        to `to_node` and traces a beam through them.

        This method returns an object of type :class:`.BeamTrace` which
        contains a dictionary (`data`) consisting of the beam parameter,
        lengths and Gouy phases at each node and component along the path traced.

        Parameters
        ----------
        q_in : :class:`.BeamParam`
            Input beam parameter at `from_node`.

        from_node : :class:`.Node`
            Node to trace from.

        to_node : :class:`.Node`
            Node to trace to.

        direction : str, optional
            Direction of ABCD matrix computation (can be 'x', 'y' or `None`), defaults
            to `None` which performs a beam trace path for both directions 'x' and 'y'.

        Returns
        -------
        trace : :class:`.BeamTrace` (or two-element tuple of)
            An object containing the data of the beam traced along
            the given path. If `direction = None` then a two-element
            tuple of :class:`.BeamTrace` instances is returned, the
            first element containing the 'x' direction trace and the
            second element containing the 'y' direction trace.

        Raises
        ------
        e1 : :class:`.NodeException`
            If either of `from_node`, `to_node` are not contained within the model.

        e2 : :class:`networkx.NetworkXNoPath`
            If no path can be found between `from_node` and `to_node`.
        """
        if q_in is None:
            raise ValueError("Argument q_in must not be None.")
        if direction is None:
            datax = OrderedDict()
            datay = OrderedDict()
        elif direction == 'x':
            datax = OrderedDict()
            datay = None
        elif direction == 'y':
            datax = None
            datay = OrderedDict()
        else: raise ValueError("Argument direction must be None, 'x' or 'y'.")

        return self._trace_path(from_node, to_node, q_in=q_in, datax=datax, datay=datay)
