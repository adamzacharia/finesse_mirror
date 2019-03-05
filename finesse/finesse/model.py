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

from .beamtrace import BeamTrace, TraceType, Tracer, TracerOut
from .components import Port, Connector, Beamsplitter, Space, FrequencyGenerator, Cavity, Wire, Joint
from .components.node import QSetMode, NodeType, OpticalNode
from .components.general import CouplingType
from .detectors import Detector
from .element import ModelElement
from .exceptions import NodeException
from .freeze import canFreeze, Freezable
from .gaussian import BeamParam
from .utilities import check_name, apply_ABCD, pairwise

@canFreeze
class Frequency(object):
    """An object representation of a frequency "bin" with
    a specific index and value.
    """
    def __init__(self, name, f=0, order=0, index=None, carrier=None, audio=False):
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
        self.__is_audio = audio
        self.__order = order
        self.__index = index
        self.__isTuned = False
        self.__carrier = weakref.ref(carrier) if carrier is not None else None
        self._freeze()

    def __repr__(self):
        return "<'{}' @ {} ({})>".format(self.name, hex(id(self)), self.__class__.__name__)

        
    def is_audio(self):
        return self.__is_audio
        
    @property
    def carrier(self):
        """The carrier frequency.

        :getter: Returns the carrier frequency if it exists, otherwise `None`
                 (read-only).
        """
        return self.__carrier() if self.__carrier is not None else None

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
        self.__tracer = Tracer(self)
        self.__gauss_commands = OrderedDict()
        self.__last_trace = None
        self.__lambda0 = 1064e-9

        # Arbitrary factor epsilon, for conversion between e.g. mechanical
        # motion and modulation at a mirror's surface.
        self.__epsilon = self.__lambda0 / (2 * np.pi)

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

        See the :mod:`networkx` documentation for further details and
        a reference to the data structures and algorithms within this
        module.

        :getter: Returns the directed graph object containing the configuration
                 (read-only).
        """
        return self.__network

    @property
    def optical_network(self):
        """A copy of the directed graph object stored by :attr:`.Model.network`
        but only containing nodes of type :class:`.OpticalNode` and only with
        edges that have couplings to optical nodes.

        :getter: Returns the optical-only directed graph (read-only).
        """
        return nx.DiGraph(
            [e for e in self.network.edges
             if self.network[e[0]][e[1]]["coupling_type"] == CouplingType.OPTICAL_TO_OPTICAL]
        )

    def __nodes_of(self, node_type):
        return [node for node in self.__network.nodes if node.type == node_type]

    @property
    def optical_nodes(self):
        """The optical nodes stored in the model.

        :getter: Returns a list of all the optical nodes in the model (read-only).
        """
        return self.__nodes_of(NodeType.OPTICAL)

    @property
    def mechanical_nodes(self):
        """The mechanical nodes stored in the model.

        :getter: Returns a list of all the mechanical nodes in the model (read-only).
        """
        return self.__nodes_of(NodeType.MECHANICAL)

    @property
    def electrical_nodes(self):
        """The electrical nodes stored in the model.

        :getter: Returns a list of all the electrical nodes in the model (read-only).
        """
        return self.__nodes_of(NodeType.ELECTRICAL)

    # NOTE: using the same naming convention as Finesse 2 for now
    @property
    def gauss_commands(self):
        """A dictionary of optical nodes that have beam parameters set manually - stores
        the nodes themselves as keys and the corresponding beam parameters as values.

        :getter: Returns the dictionary of user set beam parameter nodes (read-only).
        """
        return self.__gauss_commands

    @property
    def lambda0(self):
        """The default wavelength to use for the model.

        :getter: Returns wavelength in meters
        """
        return self.__lambda0

    @property
    def epsilon(self):
        """Scaling factor for mechanical motion to optical modulation.

        :getter: Returns epsilon.
        :setter: Sets epsilon.
        """
        return self.__epsilon

    @epsilon.setter
    def epsilon(self, value):
        self.__epsilon = value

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
        return tuple(self.__cavities.keys())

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
    def fsig(self):
        """Signal frequency of the model.

        :getter: Returns the model's signal frequency (read-only).
        """
        return self.__fsig

    @fsig.setter
    def fsig(self, value):
        self.__fsig = value

    @property
    def last_trace(self):
        """A dictionary containing the output of the most recent beam
        trace performed on the model. Stores nodes as keys and tuples
        of (qx, qy, QSetMode) as values.

        :getter: Returns the most recent beam trace output (read-only).
        """
        return self.__last_trace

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

        raise NotImplemented()
        """
        This isn't working properly yet, it just removes objects from a dictionary
        not all the graph, informing any connected components it has been removed, etc.
        """
        # if isinstance(obj, ModelElement):
        #     if self.is_built:
        #         raise Exception("Matrix has been built")
        #
        #     if obj.name in self.__components:
        #         del (self.__components[obj])
        #     elif obj.name in self.detectors:
        #         del (self.__detectors[obj])
        #     elif obj.name in self.__cavities:
        #         del (self.__cavities[obj])
        #     else:
        #         raise Exception("Element with name {} not in this model".format(obj.name))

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
            for o in obj: self.add(o)
            return

        if self.is_built:
            raise Exception("Matrix has been built")

        if obj._model is not None:
            raise Exception("Element {} already thinks it is attached to a model".format( obj.name ))

        elif isinstance(obj, Space) or isinstance(obj, Wire):
            for _ in obj._registered_connections:
                From, To = obj._registered_connections[_]
                coupling_type = obj.coupling_type(From, To)
                self.__add_connection_to_graph(_, From, To, obj, coupling_type)

            obj._set_model(self)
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
                raise Exception( "Element with name {} already added to this model".format( obj.name ))

            self.__detectors[obj] = len(self.__detectors)
            obj._set_model(self)
            self._unfreeze()

            if hasattr(self, obj.name):
                raise Exception("Not a valid component name. An attribute"
                                "called {} already exists for the Model".format( obj.name ))

            setattr(self, obj.name, obj)
            self._freeze()

        elif isinstance(obj, Cavity):
            if obj.name in self.__cavities:
                raise Exception("Cavity with name {} already added to this model".format(obj.name))

            self.__cavities[obj] = len(self.__cavities)
            obj._set_model(self)
            # if model trace not yet performed, skip trying to do a trace on the
            # cavity itself as previous q values required for the trace are not
            # yet computed
            obj.update()
            self._unfreeze()

            if hasattr(self, obj.name):
                raise Exception("Not a valid cavity name. An attribute"
                                "called {} already exists for the Model".format(obj.name))

            setattr(self, obj.name, obj)
            self._freeze()

        elif isinstance(obj, ModelElement):
            if obj.name in self.__components:
                raise Exception("Element with name {} already added to this model".format(obj.name))
            
            for _ in obj.nodes:
                self.__add_node_to_graph(_, obj)

            for _ in obj._registered_connections:
                From, To = obj._registered_connections[_]
                coupling_type = obj.coupling_type(From, To)
                self.__add_connection_to_graph(_, From, To, obj, coupling_type)

            self.__components[obj] = len(self.__components)

            obj._set_model(self)

            if hasattr(obj, "_on_add"): obj._on_add(self)

            self._unfreeze()

            if hasattr(self, obj.name):
                raise Exception("Not a valid component name. An attribute"
                                "called {} already exists for the Model".format(obj.name))

            setattr(self, obj.name, obj)
            self._freeze()
        else:
            raise Exception("Could not add object {}".format(str(obj)))


    def __add_node_to_graph(self, node, owner):
        if self.is_built:
            raise Exception("Matrix has been built")

        if not self.network.has_node(node):
            self.network.add_node(node, owner=weakref.ref(owner))

            if node.type == NodeType.OPTICAL:
                self.network.node[node]['optical'] = True
            elif node.type == NodeType.MECHANICAL:
                self.network.node[node]['mechanical'] = True
            elif node.type == NodeType.ELECTRICAL:
                self.network.node[node]['electrical'] = True
            else:
                raise Exception("Type unhandled")
        else:
            raise Exception("Node {} already added".format(node))


    def __add_connection_to_graph(self, name, From, To, owner, coupling_type):
        if self.is_built:
            raise Exception("Matrix has been built")

        for _ in [From, To]:
            if not self.network.has_node(_):
                raise Exception("Node {} hasn't been added".format(_))

        self.network.add_edge(From, To, name=name, coupling_type=coupling_type, owner=weakref.ref(owner), length=1)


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
        for edge_tuple in list(other.network.edges):
            for edge in edge_tuple:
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

        sources      = []
        sources_hash = []
        source_comp  = []

        # TODO, ddb: Should probably store references to FrequencyGenerator
        # objects in some list somewhere and iterate over them than looping
        # over everything
        for comp in self.__components:
            if not isinstance(comp, FrequencyGenerator):
                continue

            freqs = comp._registered_frequencies()
            for name, (freq, order) in freqs.items():
                if order != 0: # zeroth order frequency generator, so a frequency source
                    continue

                sources.append((freq,))
                sources_hash.append(hash(sources[-1]))
                source_comp.append((comp,name))

        # map requested frequencies to unique values
        # idx is a list of unique sources
        # inv maps any source to the unique sources so we can tell it what frequency
        # object to use
        _, idx, inv = np.unique(sources, return_index=True, return_inverse=True)
        src_freqs = []

        # make the frequency objects
        for n, i in enumerate(idx):
            freq, = sources[i]
            f = Frequency('frequency_%i'%n, f=freq, order=0, index=n)
            src_freqs.append(f)
            self.__frequencies[f.name] = f

        for n, (i, (comp, name)) in enumerate(zip(inv, source_comp)):
            # if the index is the same then the request for this frequency
            # was granted, if not then it wasn't unique and another reference
            # will be provided
            granted = (n == i)
            comp._on_response(name, granted, weakref.ref(src_freqs[i]))

        # ddb. sort this out later
        # for comp in self.__components:
        #     if isinstance(comp, FrequencyGenerator):
        #
        #         freqs = comp._registered_frequencies()
        #
        #         for name, (freq, order) in freqs.items():
        #             if order < 1:
        #                 continue
        #             # this is a modulation
        #             # TODO: probably get rid of copy, as mentioned above
        #             for carrier in copy(self.__frequencies).values():
        #                 if carrier.order > 0:
        #                     continue
        #                 fname = carrier.name + "_" + comp.name + "_psb" + str(order)
        #                 f = Frequency(fname,
        #                         f=carrier.f + freq,
        #                         order=order,
        #                         index=len(self.__frequencies)
        #                     )
        #                 comp._on_response(name, True, weakref.ref(f))
        #                 self.__frequencies[fname] = f
        #
        #                 fname = carrier.name + "_" + comp.name + "_msb" + str(order)
        #                 f = Frequency(fname,
        #                         f=carrier.f - freq,
        #                         order=order,
        #                         index=len(self.__frequencies)
        #                     )
        #                 comp._on_response(name, True, weakref.ref(f))
        #                 self.__frequencies[fname] = f

    def chain(self, *args, start=None, port=None):
        """
        Utility function for connecting multiple connectable objects in
        a sequential list together. Between each item the connection details
        can be specfied, such as length or refractive inde. This function
        also adds the elements to the model and returns those as a tuple
        to for the user to store if required.

        Examples
        --------
        Make a quick 1m cavity and store the added components into variables::

            l1, m1, m2 = ifo.chain(Laser('l1'),
                                   Mirror('m1'),
                                   1,
                                   Mirror('m2'))

        Or more specific about connection parameters by providing a dictionary.
        This dictionary is passed to the :meth:`Model.connect` method as kwargs so see
        there for which options you can specify. For optical connections we can
        set lengths and refractive index of the space::

            ifo.chain(Laser('l1'),
                      Mirror('AR'),
                      {'L':1e-2, 'nr':1.45},
                      Mirror('HR'))

        The starting point of the chain can be specfied for more complicated
        setups like a Michelson::

            ifo = Model()
            ifo.chain(Laser('lsr'), Beamsplitter('bs'))

            ifo.chain(
                1,
                Mirror('itmy'),
                1,
                Mirror('etmy'),
                start=ifo.bs,
                port=2,
            )

            ifo.chain(
                1,
                Mirror('itmx'),
                1,
                Mirror('etmx'),
                start=ifo.bs,
                port=3,
            )

        Parameters
        ----------
        start: component, optional
            This is the component to start the chain from. If None, then a completely new
            chain of components is generated.
        port: int, optional (required if `start` defined)
            The port number at the `start` component provided to start the chain from. This must
            be a free unconnected port at the `start` component or an exception will be thrown.

        Returns
        -------
        tuple
            A tuple containing the objects added. The `start` component is never returned.
        """
        import numbers

        connectors = []
        connections = []
        was_prev_connector = False

        if start is not None:
            if start not in self.components:
                raise Exception("Component %s is not in this model" % start)

            if port is None:
                raise Exception("Port keyword argument must also be"
                                "provided if specifying a start for"
                                "the chain.")

            connectors.append(start)
            was_prev_connector = True

        for i, item in enumerate(args):
            if isinstance(item, Connector):
                if was_prev_connector:
                    if i == 0 and start is not None:
                        connections.append({'port':int(port)})
                    else:
                        connections.append({})

                connectors.append(item)
                was_prev_connector = True
                self.add(item)
            elif isinstance(item, numbers.Number):
                connections.append({'L':item})

                if i == 0 and start is not None:
                    connections[-1]['port'] = int(port)

                was_prev_connector = False
            else:
                connections.append(item)
                was_prev_connector = False

        pairs = list(pairwise(connectors))

        # There should always be an equal number of connections
        # for each pair of components, otherwise we are missing something...
        assert(len(pairs) == len(connections))

        for (a, b), conn in zip(pairs, connections):
            if 'port' in conn:
                port = conn['port']
                del conn['port']
            else:
                if len(a.optical_nodes) == 2:
                    port = 1
                elif len(a.optical_nodes) == 4:
                    port = 2
                elif len(a.optical_nodes) > 4:
                    break
                else:
                    raise Exception("Unhandled: " + str(a, len(a.nodes)))

            self.connect(a, port, b, 1, **conn)

        # Don't return the starting point the user specified
        if start is None:
            return connectors
        else:
            return connectors[1:]


    def connect(self, A, B, name=None, L=0, nr=1):
        """
        Connects two ports in a model together. The ports should be of the same
        type, e.g. both optical ports.

        This method will also accept components from the user, in such cases it
        will loop through the ports and use the first one in `.ports` that is
        currently unconnected.

        Parameters
        ----------
        A : :class:`.Connector` or :class:`.Port`
            Index of `compA` port to connect from.

        B : :class:`.Connector` or :class:`.Port`
            Second component to connect (target).

        name : str
            Name of newly created :class:`.Space` or :class:`.Wire` instance.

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
            raise Exception("Matrix has already been built, you must finish"
                            "the simulation before altering its layout.")
        ports = [None, None]
        
        for item in [A, B]:
            # Check if these have been added to a model, if not add to this
            if item._model is None:
                if hasattr(item, 'component'):
                    # In case some port or node has been provided instead
                    # get the actual component to add
                    self.add(item.component)
                else:
                    self.add(item)

        # Aim here is to try and be smart and accept some more user friendly
        # inputs rather than always specifying the port name.
        for i, obj in enumerate([A, B]):
            if isinstance(obj, Port): # User gave us a port so just use that
                ports[i] = obj
            elif isinstance(obj, ModelElement):
                Np = len(A.ports)
                if Np == 1:
                    ports[i] = obj.ports[0]
                elif Np > 1:
                    for p in obj.ports:
                        if not p.is_connected:
                            ports[i] = p
                            break

                    if ports[i] is None:
                        raise Exception("No unconnected ports left at {}".format(obj.name))
                else:
                    raise Exception("Model element {} has no ports".format(obj.name))
            else:
                raise Exception("Don't know how to handle object of type {}".format(obj.__class__))

        assert(ports[0]._model == ports[1]._model)
        assert(ports[0].type == ports[1].type)

        if (ports[0].type == NodeType.OPTICAL):
            con = Space(*ports, name=name, L=L, nr=nr)
        elif (ports[0].type == NodeType.ELECTRICAL):
            con = Wire(*ports, name=name)
        elif (ports[0].type == NodeType.MECHANICAL):
            con = Joint(*ports, name=name)

        self.add(con)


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
        from .simulation import Simulation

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

    def path(self, from_node, to_node, via_node=None):
        """Retrieves an ordered list of the path trace between the
        specified nodes, excluding any spaces.

        The list is formatted as `[(node, comp_owner)]` where `comp_owner` can be
        any sub-class instance of :class:`.Connector` (except for :class:`.Space`)
        and `node` belongs to `comp_owner`.

        Parameters
        ----------
        from_node : :class:`.Node`
            Node to trace from.

        to_node : :class:`.Node`
            Node to trace to.

        via_node : :class:`.Node` (or sequence of)
            Node(s) to traverse via in the path.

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

        Examples
        --------
        The following shows the path of a 2m long Fabry-Perot cavity::

            model = Model()
            model.chain(
                Laser('lsr'), 1.0,
                Mirror('itm'),
                2.0,
                Mirror('etm')
            )

            path = model.path(
                model.lsr.nodes.n1o,
                model.etm.nodes.n2o
            )

        Here the variable `path`, when printed, would look something like::

            [(<OpticalNode lsr.n1o>, <'lsr' (Laser)>),
             (<OpticalNode itm.n1i>, <'itm' (Mirror)>),
             (<OpticalNode itm.n2o>, <'itm' (Mirror)>),
             (<OpticalNode etm.n1i>, <'etm' (Mirror)>),
             (<OpticalNode etm.n2o>, <'etm' (Mirror)>)]

        We can also specify a `via_node` (or sequence of via nodes), e.g. using the
        example above we can specify that the path should trace through the node `n2i`
        of the `itm` mirror component::

            model = Model()
            model.chain(
                Laser('lsr'), 1.0,
                Mirror('itm'),
                2.0,
                Mirror('etm')
            )

            path = model.path(
                model.lsr.nodes.n1o,
                model.etm.nodes.n2o,
                via_node=model.itm.nodes.n2i
            )

        This would then yield::

            [(<OpticalNode lsr.n1o>, <'lsr' (Laser)>),
             (<OpticalNode itm.n1i>, <'itm' (Mirror)>),
             (<OpticalNode itm.n2o>, <'itm' (Mirror)>),
             (<OpticalNode etm.n1i>, <'etm' (Mirror)>),
             (<OpticalNode etm.n1o>, <'etm' (Mirror)>),
             (<OpticalNode itm.n2i>, <'itm' (Mirror)>),
             (<OpticalNode itm.n2o>, <'itm' (Mirror)>),
             (<OpticalNode etm.n1i>, <'etm' (Mirror)>),
             (<OpticalNode etm.n2o>, <'etm' (Mirror)>)]

        i.e. a path which loops over the cavity once before traversing to the end node as before.
        """
        try:
            self.__node_exists_check(from_node)
            self.__node_exists_check(to_node)
        except NodeException: raise

        # create copy of graph with just optical nodes and optical-optical couplings
        opt_network = self.optical_network

        if via_node is None:
            try: path_between = nx.shortest_path(opt_network, from_node, to_node)
            except nx.exception.NetworkXNoPath: raise
            return [
                (node, node.component)
                for node in path_between
            ]

        if not hasattr(via_node, '__getitem__'): via_node = [via_node]

        try:
            paths = [
                nx.shortest_path(
                    opt_network, from_node, via_node[0]
                )
            ]
            # find intermediate paths
            for i, node in enumerate(via_node[:-1]):
                paths.append(
                    nx.shortest_path(
                        opt_network, node, via_node[i+1]
                    )
                )
            paths.append(
                nx.shortest_path(
                    opt_network, via_node[-1], to_node
                )
            )
        except nx.exception.NetworkXNoPath: raise

        path_between = [
            (node, node.component) for node in paths[0]
        ]

        for path in paths[1:]:
            path_between += [
                (node, node.component) for node in path
            ][1:] # don't want to repeat via node
        return path_between

    def full_path(self, from_node, to_node, via_node=None):
        """Retrieves an ordered list of the path trace between the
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

        via_node : :class:`.Node` (or sequence of)
            Node(s) to traverse via in the path.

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

        Examples
        --------
        The following shows the full path of a 2m long Fabry-Perot cavity::

            model = Model()
            model.chain(
                Laser('lsr'), 1.0,
                Mirror('itm'),
                2.0,
                Mirror('etm')
            )

            path = model.full_path(
                model.lsr.nodes.n1o,
                model.etm.nodes.n2o
            )

        Here the variable `path`, when printed, would look something like::

            [(<OpticalNode lsr.n1o>, <'s_lsr_itm' (Space)>),
             (<OpticalNode itm.n1i>, <'itm' (Mirror)>),
             (<OpticalNode itm.n2o>, <'s_itm_etm' (Space)>),
             (<OpticalNode etm.n1i>, <'etm' (Mirror)>),
             (<OpticalNode etm.n2o>, <'end' (Nothing)>)]

        We can also specify a `via_node` (or sequence of via nodes), e.g. using the
        example above we can specify that the path should trace through the node `n2i`
        of the `itm` mirror component::

            model = Model()
            model.chain(
                Laser('lsr'), 1.0,
                Mirror('itm'),
                2.0,
                Mirror('etm')
            )

            path = model.full_path(
                model.lsr.nodes.n1o,
                model.etm.nodes.n2o,
                via_node=model.itm.nodes.n2i
            )

        This would then yield::

            [(<OpticalNode lsr.n1o>, <'s_lsr_itm' (Space)>),
             (<OpticalNode itm.n1i>, <'itm' (Mirror)>),
             (<OpticalNode itm.n2o>, <'s_itm_etm' (Space)>),
             (<OpticalNode etm.n1i>, <'etm' (Mirror)>),
             (<OpticalNode etm.n1o>, <'s_itm_etm' (Space)>),
             (<OpticalNode itm.n2i>, <'itm' (Mirror)>),
             (<OpticalNode itm.n2o>, <'s_itm_etm' (Space)>),
             (<OpticalNode etm.n1i>, <'etm' (Mirror)>),
             (<OpticalNode etm.n2o>, <'end' (Nothing)>)]

        i.e. a path which loops over the cavity once before traversing to the end node as before.
        """
        from .components import Nothing

        try: nc_between = self.path(from_node, to_node, via_node=via_node)
        except (NodeException, nx.exception.NetworkXNoPath): raise
        nodes_comps_spaces = []

        for node, comp in nc_between:
            if node.is_input:
                nodes_comps_spaces.append((node, comp))
            else:
                nodes_comps_spaces.append((node, node.attached_space))
        return nodes_comps_spaces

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

    def set_q_at(self, node, q, direction=None):
        """Updates the beam parameter at a specified `node` in the
        configuration.

        This method is similar in functionality to the Finesse 2.x
        `gauss` command. Any node beam parameters set either via
        this method directly, or using the setter of :attr:`.OpticalNode.q`,
        will notify the beam tracing routine accordingly.

        Parameters
        ----------
        node : :class:`.Node`

            Node to update the beam parameter for.

        q : :class:`.BeamParam` or list/tuple of two beam parameters

            Value of the beam parameter to set.

        direction : str, optional

            Plane to set the parameter for.
        """
        if not self.__network.has_node(node):
            raise NodeException("Specified node does not exist within the model", node)

        if hasattr(q, "__getitem__") and not isinstance(q, complex):
            self.__gauss_commands[node] = (q[0], q[1], QSetMode.USER)
        else:
            if direction is None:
                raise ValueError("direction arg must not be None when setting the beam "
                                 "parameter for a node in a given plane.")
            if direction == "both":
                self.__gauss_commands[node] = (q, q, QSetMode.USER)
            elif direction == 'x':
                if node in self.__gauss_commands:
                    self.__gauss_commands[node][0] = q
                    self.__gauss_commands[node][2] = QSetMode.USER
                else:
                    self.__gauss_commands[node] = (q, None, QSetMode.USER)
            elif direction == 'y':
                if node in self.__gauss_commands:
                    self.__gauss_commands[node][1] = q
                    self.__gauss_commands[node][2] = QSetMode.USER
                else:
                    self.__gauss_commands[node] = (None, q, QSetMode.USER)

    def ABCD(self, from_node, to_node, via_node=None, direction=None):
        """Computes the ABCD matrix between `from_node` and `to_node`,
        traversing through `via_node` optionally.

        Parameters
        ----------
        from_node : :class:`.Node`
            Node to trace from.

        to_node : :class:`.Node`
            Node to trace to.

        via_node : :class:`.Node`, optional
            Optional node to trace via.

        directon : str, optional
            Direction of ABCD matrix computation (can be 'x', 'y' or `None`), defaults
            to `None` so that the matrices for both planes are returned.

        Returns
        -------
        matrix : :class:`numpy.matrix` (or two element tuple of)
            ABCD matrix between the specified nodes (or a tuple of
            matrices for both planes if `direction` is `None`).
        """
        tracer = Tracer(self)
        ABCD_x, ABCD_y = tracer.run(
            TraceType.ABCD,
            from_node=from_node, to_node=to_node, via_node=via_node
        )
        if direction == 'x':
            return ABCD_x
        if direction == 'y':
            return ABCD_y
        return ABCD_x, ABCD_y

    def beam_trace(self, startnode=None, order=None, set_symmetric=True):
        """Performs a beam trace setting/updating entries for all optical
        nodes in the :attr:`.Model.last_trace` dictionary.

        Sets the entries for all node-parameter pairs in :attr:`.Model.gauss_commands`
        first and computes eigenmodes for all the cavities within the model. Then the
        beam is propagated from the starting point through the rest of the optical
        configuration - see :ref:`tracing_manual` for details on the beam tracing
        algorithm.

        Parameters
        ----------
        startnode : :class:`.OpticalNode`, optional
            The node from which to start the trace, defaults to `None`.

        order : array like, optional
            A list of cavity instances on which to perform traces
            first (items appearing earlier in this sequence take
            precendence over later instances). Defaults to `None`.

        set_symmetric : bool, optional
            Flag to determine whether opposite node direction
            beam parameters get set to `-q.conjugate()` when
            tracing.

        Raises
        ------
        e1 : :class:`.NodeException`
            If there are no nodes in the configuration with
            a beam parameter defined.

        e2 : RuntimeError
            If a cavity within the model is unstable or if not
            all nodes have been traced upon completion.

        Returns
        -------
        out : :class:`.TracerOut`
            An object representing the results of the tracing routine.
        """
        if not len(self.__cavities) and not len(self.__gauss_commands):
            raise NodeException("A beam parameter must be defined at a "
                                "node in order to complete a beam trace. You "
                                "must add a Cavity to the model or manually "
                                "set the q at any node in the model.")

        trace_out = TracerOut()
        for node, qtuple in self.__gauss_commands.items():
            trace_out.data[node] = (qtuple[0], qtuple[1], qtuple[2])
            if set_symmetric:
                trace_out.data[node.opposite] = (
                    -qtuple[0].conjugate(),
                    -qtuple[1].conjugate(),
                    qtuple[2]
                )

        for cav in self.__cavities.keys(): # compute eigenmodes first
            cav.update()
            if cav.eigenmode_x is None or cav.eigenmode_y is None:
                raise RuntimeError("Cavity {} is unstable, unable to continue "
                                   "with tracing".format(cav))
            # don't set the node to cavities' eigenmode if this node
            # is in gauss_commands => use user set param preferentially
            if cav.source in self.__gauss_commands.keys(): continue
            trace_out.data[cav.source] = (cav.eigenmode_x, cav.eigenmode_y, QSetMode.AUTO)
            if set_symmetric:
                trace_out.data[cav.source.opposite] = (
                    -cav.eigenmode_x.conjugate(),
                    -cav.eigenmode_y.conjugate(),
                    QSetMode.AUTO
                )

        # start trace from explicitly user-defined node...
        if startnode is not None:
            self.__tracer.run(
                TraceType.SIMULATION,
                current=startnode,
                trace_out=trace_out,
                from_user=True,
                set_symmetric=set_symmetric
            )

        other_cavities = self.__cavities.keys()
        traced_cavities = set()
        # ... then start tracing from the cavities given
        # in the order parameter...
        if order is not None:
            if not hasattr(order, '__getitem__'): order = [order]

            for cav in order:
                self.__tracer.run(
                    TraceType.SIMULATION,
                    current=cav.source,
                    trace_out=trace_out,
                    from_cav=cav,
                    traced_cavs=traced_cavities,
                    set_symmetric=set_symmetric
                )

            other_cavities = list(set(self.__cavities.keys()).difference(order))
        # ... and then trace from the remaining cavities...
        for cav in other_cavities:
            self.__tracer.run(
                TraceType.SIMULATION,
                current=cav.source,
                trace_out=trace_out,
                from_cav=cav,
                traced_cavs=traced_cavities,
                set_symmetric=set_symmetric
            )

        # ... finally trace from user defined node q values
        for node in self.__gauss_commands.keys():
            self.__tracer.run(
                TraceType.SIMULATION,
                current=node,
                trace_out=trace_out,
                from_user=True,
                set_symmetric=set_symmetric
            )

        if len(trace_out.data) != len(self.optical_nodes):
            diff = list(set(self.optical_nodes).difference(trace_out.data.keys()))
            for node, qs in trace_out.data.items():
                if qs[0] is None or qs[1] is None:
                    diff.append(node)
            raise RuntimeError("Fatal error in beam tracing, not all "
                               "node q values have been set! The following "
                               "nodes have not been set: {}".format(diff))

        self.__last_trace = trace_out.data
        return trace_out

    def beam_trace_path(self, q_in, from_node, to_node, via_node=None, direction=None):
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

        via_node : :class:`.Node` (or sequence of)
            Node(s) to traverse via in the path.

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
            raise ValueError("q_in arg must not be None.")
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

        return self.__tracer.run(
            TraceType.UTILITY,
            from_node=from_node, to_node=to_node, via_node=via_node,
            q_in=q_in,
            datax=datax, datay=datay)
