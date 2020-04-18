# cython: binding=True
# cimport scipy.linalg.cython_blas as blas
import contextlib
import logging

cimport cython

cimport numpy as np
import numpy as np

import networkx as nx

from finesse.cmath cimport complex_t
from finesse.frequency cimport Frequency

cdef extern from "complex.h" nogil:
    double complex conj(double complex z)

cdef extern from "stdlib.h":
    void  free(void* ptr)
    void* malloc(size_t size)

cdef extern from "../constants.h":
    double complex COMPLEX_0

LOGGER = logging.getLogger(__name__)

cdef struct frequency_info:
    double f
    double f_car
    Py_ssize_t index
    int audio_order

ctypedef frequency_info frequency_info_t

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
        readonly unicode name
        readonly object model
        readonly bint is_matrix_sim

        list _to_update
        readonly bint is_audio
        readonly bint is_modal

        np.ndarray _input_frequencies
        frequency_info_t[:] frequency_info
        readonly tuple frequencies
        readonly int num_frequencies
        readonly dict frequency_map
        int _Nf

        # mode indices only ever need to be indexed or iterated over
        # so make it a readonly memoryview on the models' homs array
        readonly int[:, ::1] homs_view
        readonly int nhoms

        tuple _components
        tuple _detectors
        readonly dict initial_filled

        public dict _submatrices
        public dict build_ids
        void***** _submatrices_ptr # 4 index to point to a submatrix view
        type _submatrix_type

        readonly dict nodes
        public dict _node_info
        NodeInfoEntry* _c_node_info

        public np.ndarray out
        complex_t[::1] out_view

        public list _edge_owners
        list _fill_rhs
        list _compute_knm_matrices
        list _set_gouy_phases
        readonly dict ws # workspaces

    def __init__(self, model, unicode name, frequencies=None, bint is_audio=False, bint needs_matrix=True):
        self.model = model
        self.name = name
        self.is_matrix_sim = needs_matrix
        self._to_update   = []
        self.is_audio  = is_audio
        self.is_modal = model.is_modal
        self._input_frequencies = frequencies
        self.frequency_map = None
        self.nhoms = 1
        self.ws = {}
        self.any_frequencies_changing = True

        # register that this simulation is dependant on this model
        model._register_simulation(self)

    def __dealloc__(self):
        if self._c_node_info: free(self._c_node_info)
        if len(self.frequency_info): free(&(self.frequency_info[0]))

    ### NOTE: these methods are exposed with a C interface so they are defined
    ###       here in this explicit order to be consistent with the order in
    ###       the base.pxd file --- care MUST be taken to keep the ordering of
    ###       any method exposed in C consistent, otherwise UB will occur

    cdef void fill_edge_matrix_np_prod(self, tuple key, bint conjugate_output, complex_t factor, np.ndarray[np.complex128_t, ndim=2] M):
        mat = self._submatrices[key]
        np.multiply(factor, M, out=mat[:])
        if conjugate_output:
            mat[:].imag *= -1

    # Seems faster without all this...
    # @cython.boundscheck(False)
    # @cython.initializedcheck(False)
    # @cython.wraparound(False)
    cdef void fill_edge_matrix_prod(self, tuple key, bint conjugate_output, complex_t factor, np.ndarray[np.complex128_t, ndim=2, mode="c"] M):

        cdef np.ndarray[np.complex128_t, ndim=2, mode="c"] _mat = <np.ndarray[np.complex128_t, ndim=2, mode="c"]> (self._submatrices[key][:])
        cdef complex_t* mat = <complex_t*> &_mat[0,0]
        cdef complex_t* A = <complex_t*> &M[0,0]

        cdef int N = M.size
        cdef Py_ssize_t i

        #with nogil:
        if not conjugate_output:
            for i in range(N):
                mat[i] = factor*A[i]
        else:
            for i in range(N):
                mat[i] = factor*A[i]
                mat[i].imag = -mat[i].imag

    cdef void fill_edge_diagonal(self, tuple key, bint conjugate_output, np.ndarray[np.complex128_t, ndim=1, mode="c"] M):

        cdef np.ndarray[np.complex128_t, ndim=1, mode="c"] _mat = <np.ndarray[np.complex128_t, ndim=1, mode="c"]> (self._submatrices[key][:])
        cdef complex_t* mat = <complex_t*> &_mat[0]
        cdef complex_t* A = <complex_t*> &M[0]

        cdef int N = M.size
        cdef Py_ssize_t i

        #with nogil:
        if not conjugate_output:
            for i in range(N):
                mat[i] = A[i]
        else:
            for i in range(N):
                mat[i] = conj(A[i])

    cpdef _initialise_submatrices(self):
        raise NotImplementedError()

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
        return tuple(self.nodes).index(node.full_name)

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

        # update HOM stuff
        if self.modal_update():
            # non-zero error code so return None
            return None
        # (re)-fill matrices and RHS vector
        self._fill(zero_rhs, fill_rhs, fill_matrix)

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

    cpdef int modal_update(self, bint force=False):
        """Updates HOM related dependencies / properties of the model.

        These updates are as follows:

         * Execute a beam trace using the `beam_trace_args` of the model
         * Computes the scattering matrices for all components
         * Calculates the Gouy phase of spaces and Laser power coefficients

        Parameters
        ----------
        force : bool
            If true then scattering matrices and gouy phases are calculated
            even if nothing has changed in the model which would require them.

        Returns
        -------
        exit_code : int
            A value of ``0`` if successful, a value of ``1`` if an error
            was raised during the beam tracing.
        """
        if self.is_modal:
            if self.model.beam_trace(**self.model.beam_trace_args) is None:
                return 1

            if self.is_matrix_sim:
                self.compute_knm(force)

            self.set_lasertem_spaces_gouy_phase(force)

        return 0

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
        return len(self.model.network.nodes) * len(self.frequencies) * self.homs_view.shape[0]

    #def __getitem__(self, key):
    #    return self._submatrices[key]

    @contextlib.contextmanager
    def component_edge_fill(self, comp, edgestr, f1, f2, conjugate = False):
        """
        Returns a matrix for the submatrix an element has requested
        for different connections it needs. The key is::

            (element, connection_name, ifreq, ofreq)

        This is a context manager, to be used like with sim.component_edge_fill(key) as mat::

            mat[:] = computations

        Parameters
        ----------
        element : finesse.component.Connector
            The object reference that created the requests.
        connection_name : str
            String name given to the connection.
        ifreq : finesse.Frequency
            Incoming frequency.
        ofreq : finesse.Frequency
            Outgoing frequency.

        Returns
        -------
        matrix
        """
        #the two-stage nature of this will make some fill checks and hooks
        #much more safe (and powerfull)

        #this will be helpful for on-demand filling and will also help improve
        #make DC simulation of squeezers work (because post-fill transformations
        #will be needed)
        key = (comp, edgestr, f1.index, f2.index)
        mat = self._submatrices[key]
        yield mat
        #check things, or transform things here
        if conjugate:
            mat[:].imag *= -1
        return

    @contextlib.contextmanager
    def component_edge_fill2(self, comp, edgestr, f1_index, f2_index, conjugate = False):
        mat = self._submatrices[(comp, edgestr, f1_index, f2_index)]
        yield mat
        if conjugate:
            mat[:].imag *= -1
        return

    @contextlib.contextmanager
    def component_edge_fill3(self, owner_idx, conn_idx, f1_index, f2_index, conjugate = False):
        mat = self._submatrices[(owner_idx, conn_idx, f1_index, f2_index)]
        yield mat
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
        key = (comp, edgestr, f1.index, f2.index)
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
                                iodx_semantic.append((node, self.frequencies[0]))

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
            Nhom = self.homs_view.shape[0]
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
        self.homs_view     = self.model.homs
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
            self.nodes = {n: network.nodes[n]['weakref']()
                           for n in network.nodes
                           if 'optical' in network.nodes[n]}
        else:
            LOGGER.info("Building AC simulation")
            # For audio matrix we solve all types
            self.nodes = {n: network.nodes[n]['weakref']() for n in network.nodes}

        self._setup_frequencies()

        if self.is_modal:
            self.nhoms = self.homs_view.shape[0]
        else:
            self.nhoms = 1

        self._initialise_nodes()
        self._initialise_elements()

        if self.is_matrix_sim:
            self._initialise_submatrices()

        self.initial_filled = {comp : False for comp in self._components}
        # TODO (sjr) better way of getting spaces from the model -- why was Model.spaces property removed?
        self.initial_filled.update({el : False for el in self.model.elements.values()
                                     if hasattr(el, '_set_gouy_phase')})

        if self.modal_update(force=True):
            return 1

        self.out = np.zeros(self.num_equations, dtype=np.complex128)
        return 0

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

        #self.frequencies = frequencies
        #self.frequencies = np.array(frequencies, dtype=object)
        self.frequencies = tuple(frequencies)

        # We loop over frequencies a lot. Here we make a c-struct array
        # that contains the important info needed for fast filling loops etc.
        self.num_frequencies = len(frequencies)
        cdef frequency_info_t* ptr = <frequency_info_t*> malloc(self.num_frequencies * sizeof(frequency_info_t ))
        if not ptr:
            raise MemoryError()
        self.frequency_info = <frequency_info_t[:self.num_frequencies]> ptr

        tmp = []
        # cpdef doesn't like generators so have to spell this out with a for-loop
        for _ in self.frequencies:
            tmp.append(_.symbol.is_changing )
        self.any_frequencies_changing = any(tmp)
        self._Nf = len(self.frequencies)

    cpdef _initialise_nodes(self):
        from finesse.components.node import NodeType

        cdef:
            Py_ssize_t i, s_rhs_idx, s_f_idx, Nsm, Neq

            Nhom = self.nhoms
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
                Nsm = Nf    # Each frequency is a submatrix of HOMs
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
            if hasattr(el, "_fill_rhs") and self.is_matrix_sim:
                self._fill_rhs.append(el._fill_rhs)

            if hasattr(el, "_compute_knm_matrices") and self.is_matrix_sim:
                self._compute_knm_matrices.append(el._compute_knm_matrices)

            if hasattr(el, "_set_gouy_phase"):
                self._set_gouy_phases.append(el._set_gouy_phase)

            if hasattr(el, "_update_tem_gouy_phases"):
                self._set_gouy_phases.append(el._update_tem_gouy_phases)

            el._setup_changing_params()

            if hasattr(el, "_on_init") and self.is_matrix_sim:
                el._on_init(self)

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
                if self.is_matrix_sim:
                    el._on_unbuild(self)
                el._clear_changing_params()

    def __exit__(self, type_, value, traceback):
        raise NotImplementedError()

    cdef _update_frequency_info(self):
        self.frequency_map = {f.f : f for f in self.frequencies}
        cdef int i
        for i in range(self.num_frequencies):
            self.frequency_info[i].f = <double>self.frequencies[i].f
            self.frequency_info[i].index = <int>self.frequencies[i].index

    cpdef _fill(
        self,
        bint zero_rhs=True,
        bint fill_rhs=True,
        bint fill_matrix=True
    ):
        self._update_frequency_info()

        # fill_all True until we get a better method for detecting what stuff is being updated
        if fill_matrix:
            self.fill(fill_all=True)
        if zero_rhs:
            self._clear_rhs()
        if fill_rhs:
            self.fill_rhs()

    cpdef _initial_fill(self):
        self._fill()
        self.initial_filled = dict.fromkeys(self.initial_filled, True)

    cpdef _clear_workspace(self):
        self.ws.clear()
        self.ws = None

    def __copy__(self):
        raise Exception("Simulation objects can not be copied")

    def __deepcopy__(self, memo):
        raise Exception("Simulation objects can not be deepcopied")
