import contextlib
import logging

cimport cython

cimport numpy as np
import numpy as np

import networkx as nx

from finesse.cmath cimport complex_t

cdef extern from "stdlib.h":
    void  free(void* ptr)
    void* malloc(size_t size)

cdef extern from "../constants.h":
    double complex COMPLEX_0


LOGGER = logging.getLogger(__name__)


cdef struct NodeInfoEntry:
    Py_ssize_t index
    Py_ssize_t rhs_index
    Py_ssize_t freq_index
    Py_ssize_t nfreqs
    Py_ssize_t nhoms


cdef class BaseSimulation:
    """
    Base Simulation class for executing a model.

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

    cdef:
        unicode _name
        object _model

        list _to_update
        readonly bint is_audio

        np.ndarray _input_frequencies
        list _frequencies
        dict _frequency_map
        int _Nf

        int[:, ::1] _HOMs
        int _Nhom

        tuple _components
        tuple _detectors
        dict _initial_filled

        public dict _submatrices

        dict _nodes
        public dict _node_info
        NodeInfoEntry* _c_node_info

        public np.ndarray out
        complex_t[::1] out_view

        public list _edge_owners
        list _fill_rhs
        list _compute_knm_matrices
        list _set_gouy_phases

    def __init__(self, model, unicode name, frequencies=None, bint is_audio=False):
        self._model       = model
        self._name = name
        self._to_update   = []
        self.is_audio  = is_audio
        self._input_frequencies = frequencies
        self._frequency_map = None
        self._Nhom = 1

        # register that this simulation is dependant on this model
        model._register_simulation(self)

    def __dealloc__(self):
        if self._c_node_info: free(self._c_node_info)

    ### NOTE: these methods are exposed with a C interface so they are defined
    ###       here in this explicit order to be consistent with the order in
    ###       the base.pxd file --- care MUST be taken to keep the ordering of
    ###       any method exposed in C consistent, otherwise UB will occur

    cpdef Py_ssize_t findex(self, object node, Py_ssize_t freq):
        """
        Returns simulation unique index for a given frequency at this node.
        Used to refer to submatrices of HOMs in the interferometer matrix.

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
        return self.findex_fast(self.node_id(node), freq)

    cdef Py_ssize_t findex_fast(self, Py_ssize_t node_id, Py_ssize_t freq) nogil:
        cdef:
            NodeInfoEntry ni = self._c_node_info[node_id]
            Py_ssize_t freq_idx = ni.freq_index

        return freq_idx + freq

    cpdef Py_ssize_t field(self, object node, Py_ssize_t freq=0, Py_ssize_t hom=0):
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
        return self.field_fast(self.node_id(node), freq, hom)

    cdef Py_ssize_t field_fast(self, Py_ssize_t node_id, Py_ssize_t freq=0, Py_ssize_t hom=0) nogil:
        cdef:
            NodeInfoEntry ni = self._c_node_info[node_id]
            Py_ssize_t Nh = ni.nhoms
            Py_ssize_t rhs_idx = ni.rhs_index

        return rhs_idx + freq * Nh + hom

    cpdef complex_t get_DC_out(self, object node, Py_ssize_t freq=0, Py_ssize_t hom=0):
        return self.get_DC_out_fast(self.node_id(node), freq, hom)

    @cython.boundscheck(False)
    @cython.wraparound(False)
    @cython.initializedcheck(False)
    cdef complex_t get_DC_out_fast(self, Py_ssize_t node_id, Py_ssize_t freq=0, Py_ssize_t hom=0) nogil:
        cdef Py_ssize_t field_idx = self.field_fast(node_id, freq, hom)

        if self.out_view is None:
            return COMPLEX_0

        return self.out_view[field_idx]

    cpdef Py_ssize_t node_id(self, object node):
        return tuple(self._nodes).index(node.full_name)

    cpdef run(
        self,
        bint zero_rhs=True,
        bint fill_rhs=True,
        bint fill_matrix=True
    ):
        """Executes the simulation for model in its current state.

        Takes the following steps to compute an output:
         * Clears the RHS vector (if zero_rhs = True)
         * Fills the matrix (if keep_matrix = True)
         * Fills the RHS vector (if fill_rhs = True)
         * Solves
         * Fills the detector output list

        Results are saved in `Simulation.out` property.

        Parameters
        ----------
        carriers : :class:`Simulation`
            If running an audio sideband simulation then the carrier fields
            simulation object must be supplied.
        zero_rhs : boolean
            If true the input vector is not zeroed before filling. This is to enable you
            to inject custom intput vectors if desired.
        fill_rhs: boolean
            If True the input vector is filled, if not the current memory state will be used
        fill_matrix: boolean
            If True the matrix will be filled, if not the current memory state will be used
        Returns
        -------
        out : :class:`numpy.ndarray`
            The solved RHS vector.
        """
        if not self.model.is_built:
            raise Exception("Model has not been built")

        if self._fill(zero_rhs, fill_rhs, fill_matrix):
            return None

        self.solve()

        # set a memory view on out to use in get_DC_out
        self.out_view = self.out

        # TODO ddb: if audio and quantum calcs needed
        if self.is_audio and False:
            self.fill_qnoise_rhs()

        # TODO (sjr) does this method need to return self.out? doesn't seem
        #            to get used, could be cleaner to just return 0 to indicate
        #            success
        return self.out

    @property
    def is_modal(self):
        return self.model.is_modal

    @property
    def initial_filled(self):
        """A dictionary of `comp : flag` mappings where `flag` is true
        if an initial matrix fill has been performed on `comp`.
        """
        return self._initial_filled

    @property
    def frequency_map(self):
        return self._frequency_map

    @property
    def model(self):
        """A reference to the underlying :class:`.Model` instance.

        :getter: Returns a reference to the :class:`.Model` instance
                 used by this simulation (read-only).
        """
        return self._model

    @property
    def nodes(self):
        """The nodes of the underlying model.

        :getter: Returns a list of the simulation's nodes (read-only).
        """
        return self._nodes

    @property
    def homs(self):
        return self._HOMs

    @property
    def nhoms(self):
        return self._HOMs.shape[0]

    @property
    def frequencies(self):
        """The :class:`.Frequency` objects present in this simulation.

        :getter: Returns a list of the simulation's frequencies (read-only).
        """
        return self._frequencies

    @property
    def name(self):
        """Name of the simulation.

        :getter: Returns the name of the simulation (read-only).
        """
        return self._name

    @property
    def num_equations(self):
        r"""
        The number of equations the configuration consists of, given by,

        .. math::
            n_{\mathrm{eq}} = n_{\mathrm{nodes}} n_{\mathrm{freq}} n_{\mathrm{HOM}},

        where :math:`n_{\mathrm{nodes}}` is the number of nodes in the network,
        :math:`n_{\mathrm{freq}}` is the number of frequencies and
        :math:`n_{\mathrm{HOM}}` is the number of higher-order modes.

        :getter: Returns the numbers of equations describing the system (read-only).
        """
        return len(self.model.network.nodes) * len(self._frequencies) * self._HOMs.shape[0]

    #def __getitem__(self, key):
    #    return self._submatrices[key]

    @contextlib.contextmanager
    def component_edge_fill(self, comp, edgestr, f1, f2, conjugate = False):
        """
        Returns a matrix for the submatrix an element has requested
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

        this is a context manager, to be used like
        with sim.component_edge_fill(key) as mat:
          mat[:] = computations

        Returns
        -------
        matrix
        """
        #the two-stage nature of this will make some fill checks and hooks
        #much more safe (and powerfull)

        #this will be helpful for on-demand filling and will also help improve
        #make DC simulation of squeezers work (because post-fill transformations
        #will be needed)
        key = (comp, edgestr, f1, f2)
        mat = self._submatrices[key]
        yield mat
        #check things, or transform things here
        if conjugate:
            mat[:].imag *= -1
        return

    cpdef component_edge_get(self, object comp, unicode edgestr, object f1, object f2):
        """
        Returns a matrix for the submatrix an element has requested
        for different connections it needs. The key is::

            (element, connection_name, ifreq, ofreq)

        element
            is the object reference that created the requests
        connection_name
            the string name given to the connection
        ifreq
            incoming frequency
        ofreq
            outgoing frequency

        this is a context manager, to be used like::

            with sim.component_edge_fill(key) as mat:
                mat[:] = computations

        Returns
        -------
        matrix
        """
        key = (comp, edgestr, f1, f2)
        return self._submatrices[key]

    cpdef compute_knm(self, bint force=False):
        for fn in self._compute_knm_matrices:
            fn(self, force)

    def iter_edges(self):
        from finesse.components.node import NodeType
        from finesse.frequency import FrequencyGenerator

        _done = {}
        for owner in self._edge_owners:
            if owner in _done:
                continue

            couples_f = isinstance(owner, FrequencyGenerator)

            # For each connection this element wants...
            for name in owner._registered_connections:
                nio = tuple((owner.nodes[_] for _ in owner._registered_connections[name]))  # convert weak ref (input, output)
                # If we are a carrier matrix only compute optics, no AC
                if not self.is_audio:
                    if (nio[0].type is not NodeType.OPTICAL or nio[1].type is not NodeType.OPTICAL):
                        continue

                # Loop over all the frequencies we can couple between and add
                # submatrixes to the overall model
                for i, ifreq in enumerate(self.frequencies):
                    for j, ofreq in enumerate(self.frequencies):
                        #for k in range(Nhom):
                        # For each input and output frequency check if our
                        # element wants to couple them at this
                        if couples_f and not owner._couples_frequency(self, name, ifreq, ofreq):
                            continue
                        elif not couples_f and ifreq != ofreq:
                            # If it doesn't couple frequencies and the
                            # frequencies are different then ignore
                            continue

                        iodx_semantic = []  # submatrix indices
                        # Get simulation unique indices for submatrix
                        # position. How we get these depends on the type of
                        # the nodes involved
                        for freq, node in zip((ifreq, ofreq), nio):
                            if node.type is NodeType.OPTICAL:
                                iodx_semantic.append((node, freq))
                            else:
                                # Mechanical and electrical don't have multiple
                                # freqs, so always use the zeroth frequency index
                                iodx_semantic.append((node, self._frequencies[0]))

                        n_fr, n_to = iodx_semantic
                        yield (n_fr, n_to)
            _done[owner] = True

    def get_changing_edges(self):
        """
        Returns
        -------
        set() of the node-obj, freq-obj pairs
        (TODO should perhaps be node-name and freq-idx)
        """
        edges_changing = set()
        edges_phys, nodes  = self.model.get_changing_edges_elements()
        #TODO
        for Mn_fr, Mn_to in self.iter_edges():
            n_fr, f_fr = Mn_fr
            n_to, f_to = Mn_to

            if (n_fr.full_name, n_to.full_name) in edges_phys:
                edges_changing.add((Mn_fr, Mn_to))
        return edges_changing

    cpdef set_lasertem_spaces_gouy_phase(self, bint force=False):
        for fn in self._set_gouy_phases:
            fn(self, force)

    cpdef fill(self, bint fill_all=True):
        if fill_all:
            todo = self._edge_owners
        else:
            todo = self._to_update

        for owner in todo:
            owner._fill_matrix(self)

    cpdef fill_rhs(self):
        for fn in self._fill_rhs:
            fn(self)

    cpdef fill_qnoise_rhs(self):
        from finesse.components.node import NodeType

        if self.is_modal:
            Nhom = self._HOMs.shape[0]
        else:
            Nhom = 1

        for comp in self._components:
            # Fill in all open port vacuum contributions
            for port in comp.ports:
                if port.type != NodeType.OPTICAL or port.is_connected:
                    continue
                for freq in self.frequencies:
                    for hom in range(Nhom):
                        idx = self.field(port.i, freq.index, hom)
                        self._Mq[idx] = self.model._UNIT_VACUUM / 2 * (1 + freq.carrier.f / self.model.f0)
            # Then ask components for their noise contributions
            if hasattr(comp, "_fill_qnoise_rhs"):
                comp._fill_qnoise_rhs(self)

    def get_frequency_object(self, frequency):
        """
        This returns a :class:`finesse.frequency.Frequency` object.

        Parameters
        ----------
        f : Number or :class:`finesse.element.Symbol`
            Frequency to search for in this simulation
        """
        from finesse.element import Symbol

        if isinstance(frequency, Symbol):
            if frequency.is_changing:
                # if it's tunable we want to look for the symbol that is just this
                # lasers frequency, as it will be changing
                for f in self.frequencies:
                    if f.symbol == frequency:
                        return f

        f_value = float(frequency)
        # otherwise do some value comparisons
        for f in self.frequencies:
            if float(f.f) == f_value:
                return f

        return None

    def _initialise(self):
        self._HOMs         = self.model.homs.copy()
        self._components   = self.model.components
        self._detectors    = self.model.detectors
        self._submatrices  = {} #OrderedDict()
        self._node_info    = {} #OrderedDict()
        self.out_view = None

        network = self.model.network

        if not self.is_audio:
            LOGGER.info("Building DC simulation")
            # For now we just get all the optical nodes to simulate in the DC matrix
            # convert from weakrefs
            self._nodes = {n: network.nodes[n]['weakref']()
                           for n in network.nodes
                           if 'optical' in network.nodes[n]}
        else:
            LOGGER.info("Building AC simulation")
            # For audio matrix we solve all types
            self._nodes = {n: network.nodes[n]['weakref']() for n in network.nodes}

        self._setup_frequencies()

        if self.is_modal:
            self._Nhom = self._HOMs.shape[0]
        else:
            self._Nhom = 1

        self._initialise_nodes()
        self._initialise_elements()
        self._initialise_submatrices()

        self._initial_filled = {comp : False for comp in self._components}
        # TODO (sjr) better way of getting spaces from the model -- why was Model.spaces property removed?
        self._initial_filled.update({el : False for el in self.model.elements.values()
                                     if hasattr(el, '_set_gouy_phase')})

        if self.is_modal:
            # Do an initial beam trace - important for retrace off models to prevent
            # the constant trace results corresponding to first axis point rather than
            # initial state of the model file
            self.model.beam_trace(**self.model.beam_trace_args)

            # force initial computation of knm matrices and gouy phases
            # as trace_changed flag would prevent it otherwise
            self.compute_knm(force=True)
            self.set_lasertem_spaces_gouy_phase(force=True)

        self.out = np.zeros(self.num_equations, dtype=np.complex128)

    cpdef _setup_frequencies(self):
        from finesse.frequency import Frequency, generate_frequency_list

        # If no frequencies were specified then generate a default set
        if self._input_frequencies is None:
            self._input_frequencies = generate_frequency_list(self.model)

        frequencies = []

        LOGGER.info('Generating simulation with carrier frequencies %s', self._input_frequencies)
        # Now loop over the requested frequencies for this simulation
        # and generate the frequency bin objects
        if not self.is_audio:
            for i, f in enumerate(self._input_frequencies):
                frequencies.append(
                    Frequency(str(f.eval(keep_changing_symbols=True)), self, f, index=i)
                )
        else:
            for i, f in enumerate(self._input_frequencies):
                fp = f + self.model.fsig.f.ref
                fm = f - self.model.fsig.f.ref
                frequencies.append(
                    Frequency(str(fp.eval(keep_changing_symbols=True)),
                              self, fp, index=2*i, audio_order=1,
                              audio=True, audio_carrier_index=i)
                )
                frequencies.append(
                    Frequency(str(fm.eval(keep_changing_symbols=True)),
                              self, fm, index=2*i+1, audio_order=-1,
                              audio=True, audio_carrier_index=i)
                )

        # TODO (sjr) more detailed profiling of multi-freq sims --- storing frequencies as ndarray
        #            and making memory view of it to do a C for loop in
        #            matrixfill.pyx : mirror_fill is v. slightly slower for single freq
        #            simulations, so leaving as a list for now.

        self._frequencies = frequencies
        #self._frequencies = np.array(frequencies, dtype=object)
        self._Nf = len(self._frequencies)

    cpdef _initialise_nodes(self):
        from finesse.components.node import NodeType

        cdef:
            Py_ssize_t i, s_rhs_idx, s_f_idx, Nsm, Neq

            Nhom = self._Nhom
            Nf   = self._Nf

            int Nnodes = len(self.nodes)
            NodeInfoEntry node_info_entry

        assert(Nhom > 0)
        assert(Nf > 0)

        s_rhs_idx = 0
        s_f_idx = 0

        self._c_node_info = <NodeInfoEntry*> malloc(Nnodes * sizeof(NodeInfoEntry))
        if not self._c_node_info:
            raise MemoryError()

        for i, n in enumerate(self.nodes.values()):
            if n.type is NodeType.OPTICAL:
                #(index, RHS index, frequency index, num freqs, num HOM)
                Nsm   = Nf  # Each frequency is a submatrix of HOMs
                Neq = Nhom  # Number of equations in each submatrix
            elif n.type is NodeType.MECHANICAL:
                # Mechanics only has single-sided audio frequency term
                # TODO ddb: I suppose you could also have HOM mechanical resonances such as PI here
                Nsm = 1
                Neq = 1
            elif n.type is NodeType.ELECTRICAL:
                Nsm = 1  # TODO ddb: add electronic frequencies, will need new frequency list in the models
                Neq = 1  # no higher order modes of electronics as far as I'm aware...
            else:
                raise Exception("Not handled")


            node_info_entry = NodeInfoEntry(i, s_rhs_idx, s_f_idx, Nsm, Neq)
            self._node_info[n] = node_info_entry
            self._c_node_info[i] = node_info_entry

            s_rhs_idx += Neq * Nsm  # Track how many equations we are going through
            s_f_idx   += Nsm  # keep track of how many frequencies*nodes


    cpdef _initialise_elements(self):
        # Store all the edge owners we'll need to loop over and call fill on
        self._edge_owners = []
        # use set for unique edges
        for el in set(nx.get_edge_attributes(self.model.network, "owner").values()):
            self._edge_owners.append(el())

        # Store all the elements that might fill the RHS
        self._fill_rhs = []
        self._compute_knm_matrices = []
        self._set_gouy_phases = []

        # Get any callbacks for the elements in the model
        # tell the element that we have now built the model and it
        # should do some initialisations for running simulations
        for el in self.model.elements.values():
            if hasattr(el, "_fill_rhs"):
                self._fill_rhs.append(el._fill_rhs)

            if hasattr(el, "_compute_knm_matrices"):
                self._compute_knm_matrices.append(el._compute_knm_matrices)

            if hasattr(el, "_set_gouy_phase"):
                self._set_gouy_phases.append(el._set_gouy_phase)
            if hasattr(el, "_update_tem_gouy_phases"):
                self._set_gouy_phases.append(el._update_tem_gouy_phases)

            if hasattr(el, "_on_build"):
                el._on_build(self)

    def solve(self):
        """
        Solves the current state of the simulation. `self.out` should be populated with the solution vector
        once this has been called.
        """
        raise NotImplementedError()

    def __enter__(self):
        """
        When entered the Simulation object will create the matrix to be used in
        the simulation.

        This is where the matrix gets allocated and constructed. It will expect
        that the model structure does not change after this until it has been
        exited.
        """
        raise NotImplementedError()

    def _unbuild(self):
        # let elements know that we have now finished this
        # simulation and do any cleanup if they need to
        for el in self.model.elements.values():
            if hasattr(el, "_on_unbuild"):
                el._on_unbuild(self)

    def __exit__(self, type_, value, traceback):
        raise NotImplementedError

    cpdef _initial_fill(self):
        self._fill()
        self._initial_filled = dict.fromkeys(self._initial_filled, True)

    cpdef _fill(
        self,
        bint zero_rhs=True,
        bint fill_rhs=True,
        bint fill_matrix=True
    ):
        if self.is_modal:
            if self.model.beam_trace(**self.model.beam_trace_args) is None:
                return 1

            # explicitly set force to False here as we want to make sure (if some default
            # values are changed in the future) that re-computing of knm matrices and
            # gouy phases are only performed if necessary
            self.compute_knm(force=False)
            self.set_lasertem_spaces_gouy_phase(force=False)

        self._frequency_map = {f.f : f for f in self.frequencies}

        # fill_all True until we get a better method for detecting what stuff is being updated
        if fill_matrix:
            self.fill(fill_all=True)
        if zero_rhs:
            self._clear_rhs()
        if fill_rhs:
            self.fill_rhs()

        return 0

    def __copy__(self):
        raise Exception("Simulation objects can not be copied")

    def __deepcopy__(self, memo):
        raise Exception("Simulation objects can not be deepcopied")
