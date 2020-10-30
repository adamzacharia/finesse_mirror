# cython: profile=True

import contextlib
import logging

cimport cython

cimport numpy as np
import numpy as np

import networkx as nx

from finesse.cymath cimport complex_t
from finesse.cymath.complex cimport conj
from finesse.cymath.math cimport float_eq
from finesse.cymath.gaussbeam cimport transform_q
from finesse.element cimport ElementWorkspace
from finesse.frequency cimport Frequency
from finesse.components.workspace cimport ConnectorCallbacks
from finesse.components.node import NodeType
from finesse.components.modal.cavity cimport CavityWorkspace
from finesse.components.modal.mirror cimport (
    MirrorWorkspace,
    initialise_knm_workspaces as init_mirror_knm_ws,
    free_knm_workspaces as free_mirror_knm_ws,
    flag_changing_knm_workspaces as flag_changing_mirror_knm,
    update_changing_knm_workspaces as update_mirror_knm_ws,
    compute_scattering_matrices as compute_mirror_knm
)
from finesse.components.modal.beamsplitter cimport (
    BeamsplitterWorkspace,
    initialise_knm_workspaces as init_bs_knm_ws,
    free_knm_workspaces as free_bs_knm_ws,
    flag_changing_knm_workspaces as flag_changing_bs_knm,
    update_changing_knm_workspaces as update_bs_knm_ws,
    compute_scattering_matrices as compute_bs_knm
)
from finesse.components.modal.lens cimport (
    LensWorkspace,
    initialise_knm_workspaces as init_lens_knm_ws,
    free_knm_workspaces as free_lens_knm_ws,
    flag_changing_knm_workspaces as flag_changing_lens_knm,
    update_changing_knm_workspaces as update_lens_knm_ws,
    compute_scattering_matrices as compute_lens_knm
)
from finesse.components.modal.modulator cimport (
    ModulatorWorkspace,
    initialise_knm_workspaces as init_mod_knm_ws,
    free_knm_workspaces as free_mod_knm_ws,
    flag_changing_knm_workspaces as flag_changing_mod_knm,
    update_changing_knm_workspaces as update_mod_knm_ws,
    compute_scattering_matrices as compute_mod_knm
)
from finesse.components.modal.isolator cimport (
    IsolatorWorkspace,
    initialise_knm_workspaces as init_isol_knm_ws,
    free_knm_workspaces as free_isol_knm_ws,
    flag_changing_knm_workspaces as flag_changing_isol_knm,
    update_changing_knm_workspaces as update_isol_knm_ws,
    compute_scattering_matrices as compute_isol_knm
)
from finesse.components.modal.space cimport (
    SpaceWorkspace,
    set_gouy_phase
)
from finesse.components.modal.laser cimport (
    LaserWorkspace,
    set_tem_gouy_phases
)

from cpython.ref cimport PyObject
from libc.stdio cimport printf


cdef extern from "stdlib.h":
    void  free(void* ptr)
    void* malloc(size_t size)
    void* calloc(size_t N, size_t size)

cdef extern from "constants.h":
    long double PI
    double C_LIGHT
    double complex COMPLEX_0


LOGGER = logging.getLogger(__name__)


cdef class FrequencyContainer:
    def __init__(self, frequencies):
        self.size = len(frequencies)
        self.frequencies = frequencies
        cdef frequency_info_t* ptr = <frequency_info_t*> malloc(self.size * sizeof(frequency_info_t))
        if not ptr:
            raise MemoryError()
        self.frequency_info = <frequency_info_t[:self.size]> ptr

    def __dealloc__(self):
        if self.size:
            free(&(self.frequency_info[0]))


cdef class ModelData:
    pass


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

    def __init__(self, model, unicode name, frequencies=None, bint is_audio=False, bint needs_matrix=True):
        self.model = model
        self.name = name
        self.is_matrix_sim = needs_matrix
        self.is_audio  = is_audio
        self.is_modal = model.is_modal
        self._input_frequencies = frequencies
        self.frequency_map = None
        self.nhoms = 1
        self.any_frequencies_changing = True
        self.frequency_info = None
        self._c_node_info = NULL
        self.trace = NULL
        self.ptr_to_refill = NULL
        self.DC = None
        self.mechanical_frequencies = {}
        self.electrical_frequencies = {}

        # register that this simulation is dependant on this model
        model._register_simulation(self)

    def __dealloc__(self):
        if self._c_node_info != NULL:
            free(self._c_node_info)
        if self.trace != NULL:
            free(self.trace)
        if self.ptr_to_refill != NULL:
            free(self.ptr_to_refill)
        if self.frequency_info is not None and len(self.frequency_info):
            free(&(self.frequency_info[0]))

    cdef _initialise_submatrices(self):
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

    cdef inline Py_ssize_t field_fast_2(
        self,
        Py_ssize_t node_rhs_idx,
        Py_ssize_t num_hom,
        Py_ssize_t freq,
        Py_ssize_t hom) nogil:
        """Inlined function to return field index fast."""
        return node_rhs_idx + freq * num_hom + hom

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

    cpdef complex_t get_key_out(self, unicode rhs_key, object node, Py_ssize_t freq=0, Py_ssize_t hom=0):
        return self.get_key_out_fast(rhs_key, self.node_id(node), freq, hom)

    @cython.boundscheck(False)
    @cython.wraparound(False)
    @cython.initializedcheck(False)
    cdef complex_t get_key_out_fast(self, unicode rhs_key, Py_ssize_t node_id, Py_ssize_t freq=0, Py_ssize_t hom=0):
        raise NotImplementedError()

    cpdef Py_ssize_t node_id(self, object node):
        if type(node) is str:
            return self.nodes_idx[node]
        else:
            return self.nodes_idx[node.full_name]

    cpdef int modal_update(self) except -1:
        """Updates HOM related dependencies / properties of the model.

        These updates are as follows:

         * Execute a beam trace on the changing trace trees
         * Computes the changing scattering matrices
         * Calculates the Gouy phase of Spaces and Laser power coefficients

        Returns
        -------
        exit_code : int
            A value of ``0`` if successful, a value of ``1`` if an error
            was raised during the beam tracing.
        """
        cdef bint beam_trace_valid

        if self.is_modal and not self.is_audio:
            self.update_cavities()
            beam_trace_valid = self.trace_beam()
            if not beam_trace_valid:
                return 1

            # compute the changing scattering matrices
            if self.is_matrix_sim:
                self.compute_knm_matrices()

            # update the changing Gouy phases at spaces
            # and TEM Gouy phases at lasers
            return self.set_gouy_phases()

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
    def component_edge_fill3(self, owner_idx, conn_idx, f1_index, f2_index):
        mat = self._submatrices[(owner_idx, conn_idx, f1_index, f2_index)]
        yield mat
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

    cdef solve(self):
        """
        Solves the current state of the simulation. `self.out` should be populated with the solution vector
        once this has been called.
        """
        raise NotImplementedError()

    cdef _clear_rhs(self):
        raise NotImplementedError()

    cdef initial_fill(self):
        cdef ConnectorWorkspace ws

        self._init_frequency_info()

        for ws in self.to_initial_fill:
            ws.update_parameter_values()
            if ws.fn_c is not None:
                ws.fn_c.func(ws)
            elif ws.fn_py is not None:
                ws.fn_py(ws)

    cdef refill(self):
        cdef int i
        cdef ConnectorWorkspace ws
        if self.any_frequencies_changing:
            self._update_frequency_info()

        for i in range(self.num_to_refill):
            ws = <ConnectorWorkspace>self.ptr_to_refill[i]
            # TODO (sjr) Probably don't need this update call for now
            #            (see start of self.run method)
            ws.update_parameter_values()
            if ws.fn_c is not None:
                ws.fn_c.func(ws)
            elif ws.fn_py is not None:
                ws.fn_py(ws)

    cdef fill_rhs(self):
        cdef ConnectorWorkspace ws
        for ws in self.to_rhs_fill:
            ws.update_parameter_values()
            if ws.fn_rhs_c is not None:
                ws.fn_rhs_c.func(ws)
            elif ws.fn_rhs_py is not None:
                ws.fn_rhs_py(ws)

    cdef fill_qnoise_rhs(self):
        cdef ConnectorWorkspace ws
        cdef frequency_info_t freq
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
                for i in range(self.num_frequencies):
                    freq = self.frequency_info[i]
                    qn = self.model._UNIT_VACUUM / 2 * (1 + freq.f_car / self.model.f0)
                    for hom in range(Nhom):
                        self.set_source(port.i, freq.index, hom, qn, "quantum_noise")

        # Then ask components for their noise contributions
        for ws in self.to_qnoise_rhs_fill:
            if ws.fn_qnoise_rhs_c is not None:
                ws.fn_qnoise_rhs_c.func(ws)
            elif ws.fn_qnoise_rhs_py is not None:
                ws.fn_qnoise_rhs_py(ws)

    cdef void update_all_parameter_values(self):
        cdef:
            ElementWorkspace ews
            ConnectorWorkspace ws

            Py_ssize_t i
            # TODO (sjr) Should probably cache these or move away from
            #            lists for best performance
            Py_ssize_t Nvws = len(self.variable_workspaces)
            Py_ssize_t Ncws = len(self.workspaces)

        for i in range(Nvws):
            ews = self.variable_workspaces[i]
            ews.update_parameter_values()

        for i in range(Ncws):
            ws = self.workspaces[i]
            ws.update_parameter_values()

    cdef void update_cavities(self):
        cdef CavityWorkspace ws
        for ws in self.cavity_workspaces.values():
            ws.update()

    cdef void compute_knm_matrices(self):
        cdef:
            ConnectorWorkspace ws
            MirrorWorkspace mws
            BeamsplitterWorkspace bws
            LensWorkspace lws
            ModulatorWorkspace mdws
            IsolatorWorkspace isws

        for ws in self.to_scatter_matrix_compute:
            if isinstance(ws, MirrorWorkspace):
                mws = <MirrorWorkspace> ws
                update_mirror_knm_ws(mws)
                compute_mirror_knm(mws)
            elif isinstance(ws, BeamsplitterWorkspace):
                bws = <BeamsplitterWorkspace> ws
                update_bs_knm_ws(bws)
                compute_bs_knm(bws)
            elif isinstance(ws, LensWorkspace):
                lws = <LensWorkspace> ws
                update_lens_knm_ws(lws)
                compute_lens_knm(lws)
            elif isinstance(ws, ModulatorWorkspace):
                mdws = <ModulatorWorkspace> ws
                update_mod_knm_ws(mdws)
                compute_mod_knm(mdws)
            elif isinstance(ws, IsolatorWorkspace):
                isws = <IsolatorWorkspace> ws
                update_isol_knm_ws(isws)
                compute_isol_knm(isws)

    cdef void _set_audio_knm_matrices(self):
        cdef:
            ConnectorWorkspace ws, ws_dc
            MirrorWorkspace mws, mws_dc
            BeamsplitterWorkspace bws, bws_dc
            LensWorkspace lws, lws_dc
            ModulatorWorkspace mdws, mdws_dc
            IsolatorWorkspace isws, isws_dc

            Py_ssize_t i
            Py_ssize_t N = len(self.to_scatter_matrix_compute)

        if N != len(self.DC.to_scatter_matrix_compute):
            raise RuntimeError(
                "Bug encountered! Lengths of scattering matrix connector "
                "workspaces are different between carrier and signal simulations!"
            )

        for i in range(N):
            ws = self.to_scatter_matrix_compute[i]
            ws_dc = self.DC.to_scatter_matrix_compute[i]
            if type(ws) != type(ws_dc):
                raise RuntimeError(
                    "Bug encountered! Mismatch in types between ordered "
                    "workspaces in carrier and signal simulations."
                )

            if isinstance(ws, MirrorWorkspace):
                mws = <MirrorWorkspace> ws
                mws_dc = <MirrorWorkspace> ws_dc
                mws.K11 = mws_dc.K11
                mws.K22 = mws_dc.K22
                mws.K12 = mws_dc.K12
                mws.K21 = mws_dc.K21
            elif isinstance(ws, BeamsplitterWorkspace):
                bws = <BeamsplitterWorkspace> ws
                bws_dc = <BeamsplitterWorkspace> ws_dc
                bws.K12 = bws_dc.K12
                bws.K21 = bws_dc.K21
                bws.K34 = bws_dc.K34
                bws.K43 = bws_dc.K43
                bws.K13 = bws_dc.K13
                bws.K31 = bws_dc.K31
                bws.K24 = bws_dc.K24
                bws.K42 = bws_dc.K42
            elif isinstance(ws, LensWorkspace):
                lws = <LensWorkspace> ws
                lws_dc = <LensWorkspace> ws_dc
                lws.K12 = lws_dc.K12
                lws.K21 = lws_dc.K21
            elif isinstance(ws, ModulatorWorkspace):
                mdws = <ModulatorWorkspace> ws
                mdws_dc = <ModulatorWorkspace> ws_dc
                mdws.K12 = mdws_dc.K12
                mdws.K21 = mdws_dc.K21
            elif isinstance(ws, IsolatorWorkspace):
                isws = <IsolatorWorkspace> ws
                isws_dc = <IsolatorWorkspace> ws_dc
                isws.K12 = isws_dc.K12
                isws.K21 = isws_dc.K21

    cdef int set_gouy_phases(self) except -1:
        cdef ConnectorWorkspace ws
        for ws in self.workspaces:
            if isinstance(ws, SpaceWorkspace):
                if set_gouy_phase(<SpaceWorkspace>ws) == -1:
                    return -1
            elif isinstance(ws, LaserWorkspace):
                set_tem_gouy_phases(<LaserWorkspace>ws)

        return 0

    cpdef int run(self, bint clear_fill_rhs) except -1:
        """Executes the simulation for model in its current state.

        Takes the following steps to compute an output:
         * Clears the RHS vector
         * Fills the matrix
         * Fills the RHS vector
         * Solves
         * Fills the detector output list

        Results are saved in `Simulation.out` property.

        Returns
        -------
        integer
            0 if success
            1 if modal update failed
            -1 if exception raised
        """
        # NOTE (sjr) Just updating all parameter values on each call to run for
        #            now. This may not be the most optimal thing to do, but it
        #            avoids duplicating these parameter update calls in different
        #            places (e.g. refill, compute_knm_matrices, set_gouy_phases) and
        #            should be safe in that no parameters get accidentally missed at
        #            any data point.
        self.update_all_parameter_values()

        # update HOM stuff
        cdef int status
        status = self.modal_update()
        # immediately return if invalid beam trace region encountered
        # no need to go ahead and fill or solve as they won't be used
        if status:
            return status

        # (re)-fill matrices, RHS vector, then solve the matrix
        if clear_fill_rhs:
            self._clear_rhs()
            self.fill_rhs()
        self.refill()
        self.solve()

        # TODO ddb: if audio and quantum calcs needed
        if self.is_audio:
            self.fill_qnoise_rhs()
        return 0

    def get_frequency_object(self, frequency):
        """Get the frequency object corresponding to the specified frequency.

        Parameters
        ----------
        f : number or :class:`.Symbol`
            Frequency to search for in this simulation.

        Returns
        -------
        :class:`.Frequency`
            The frequency object.
        """
        from finesse.symbols import Symbol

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
        model_homs = self.model.homs
        self.homs_view     = self.model.homs
        self._components   = self.model.components
        self._detectors    = self.model.detectors
        self._submatrices  = {}
        self.out_view = None

        self.model_data = ModelData()
        self.model_data.UNIT_VACUUM = self.model._UNIT_VACUUM
        self.model_data.EPSILON0_C = self.model._EPSILON0_C
        self.model_data.lambda0 = self.model.lambda0
        self.model_data.f0 = C_LIGHT / self.model_data.lambda0
        self.model_data.k0 = 2.0 * PI / self.model_data.lambda0
        self.model_data.homs_view = model_homs
        self.model_data.maxtem = np.max(model_homs[:, 0] + model_homs[:, 1])
        self.model_data.num_HOMs = len(model_homs)
        self.model_data.x_scale = self.model._x_scale
        if self.model.fsig.f.value is None:
            self.model_data.fsig = 0
        else:
            self.model_data.fsig = self.model.fsig.f.value
        self.model_data.zero_K00 = self.model.phase_config.ZERO_K00
        self.model_data.zero_tem00_gouy = self.model.phase_config.ZERO_TEM00_GOUY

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
        # Faster look up for node indices
        self.nodes_idx = {n.full_name : i for i, n in enumerate(self.nodes.values())}

        if self.is_modal:
            self.nhoms = self.homs_view.shape[0]
        else:
            self.nhoms = 1

        # NOTE (sjr) Need to ensure a beam trace has been performed before
        #            the next few calls as trace data is required for these
        cdef TraceForest model_trace_forest = self.model._trace_forest
        if self.is_modal and not self.is_audio:
            self.model.beam_trace(**self.model.beam_trace_args)

        # construct the forest of changing trace trees - need to do this
        # here as the _get_workspace method of Connectors requires the
        # simulation trace_forest field to be initialised when making
        # the refill flags
        self.trace_forest = model_trace_forest.make_changing_forest()

        self._initialise_nodes()
        self._initialise_frequencies()
        self._fill_node_info()
        self._initialise_elements()

        self.update_all_parameter_values()

        if self.is_modal:
            if not self.is_audio:
                # compute all the initial:
                #     - scattering matrices
                #     - space Gouy phases
                #     - laser tem Gouy phases
                self.compute_knm_matrices()
                self.set_gouy_phases()
                # ... then determine which beam parameters will be changing
                # so that only the items from above which change get
                # re-computed on subsequent calls to their respective functions
                self._determine_changing_beam_params()
            else:
                # Set the Knm matrices for each workspace to the corresponding
                # carrier simulations - avoiding re-computation and copying
                self._set_audio_knm_matrices()

        if self.is_matrix_sim:
            self._initialise_submatrices()

    cpdef _initialise_frequencies(self):
        #-------------------------------------------------------------------------------------------
        # Optical frequencies
        #-------------------------------------------------------------------------------------------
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
        self.frequencies = tuple(frequencies)
        # We loop over frequencies a lot. Here we make a c-struct array
        # that contains the important info needed for fast filling loops etc.
        self.num_frequencies = len(frequencies)
        cdef frequency_info_t* ptr = <frequency_info_t*> malloc(self.num_frequencies * sizeof(frequency_info_t ))
        if not ptr:
            raise MemoryError()
        self.frequency_info = <frequency_info_t[:self.num_frequencies]> ptr
        self.any_frequencies_changing = False
        # Global flag for if any frequency is changing
        for _f in self.frequencies:
            if _f.symbol.is_changing:
                self.any_frequencies_changing = True
                break

        if self.is_audio:
            # Audio matrix frequencies are more complicated as they can have multiple frequencies
            # in mechanical and electrical, on a per-node basis...
            fsig = FrequencyContainer(
                (Frequency("fsig", self, self.model.fsig.f.ref, index=0), )
            )

            for node in self.nodes.values():
                if node.type == NodeType.OPTICAL:
                    continue

                #-----------------------------------------------------------------------------------
                # Mechanical frequencies
                #-----------------------------------------------------------------------------------
                # By default mechanical frequencies just have a single frequency at the Model.fsig.f
                # However for more complicated systems we can have multiple frequencies.
                elif node.type == NodeType.MECHANICAL:
                    fs = []
                    freqs = node.frequencies
                    if len(freqs) == 1 and freqs[0] == self.model.fsig.f.ref:
                        # Most components will just use a single fsig so reuse same object
                        # for efficient filling later
                        self.mechanical_frequencies[node] = fsig
                    else:
                        for i, sym in enumerate(node.frequencies):
                            fs.append(
                                Frequency(
                                    str(fm.eval(keep_changing_symbols=True)),
                                    self,
                                    sym,
                                    index=i,
                                )
                            )
                        self.mechanical_frequencies[node] = FrequencyContainer(tuple(fs))

                #-----------------------------------------------------------------------------------
                # Electrical frequencies
                #-----------------------------------------------------------------------------------
                elif node.type == NodeType.ELECTRICAL:
                    self.electrical_frequencies[node] = fsig
                else:
                    raise ValueError("Unexpected")

            # Get the unique FrequencyContainer objects for filling the info of.
            # This could be more optimal and dive into the references and check if
            # frequency containers are actually unique, but this mostly just stops
            # there being 100s of fsig containers
            # TODO - optimise this away from a tuple
            self.unique_fcnt = tuple(
                set(self.mechanical_frequencies.values()) |
                set(self.electrical_frequencies.values())
            )


    cdef bint _initialise_knm_workspaces(self, ConnectorWorkspace ws):
        if isinstance(ws, MirrorWorkspace):
            init_mirror_knm_ws(<MirrorWorkspace>ws)
        elif isinstance(ws, BeamsplitterWorkspace):
            init_bs_knm_ws(<BeamsplitterWorkspace>ws)
        elif isinstance(ws, LensWorkspace):
            init_lens_knm_ws(<LensWorkspace>ws)
        elif isinstance(ws, ModulatorWorkspace):
            init_mod_knm_ws(<ModulatorWorkspace>ws)
        elif isinstance(ws, IsolatorWorkspace):
            init_isol_knm_ws(<IsolatorWorkspace>ws)
        else:
            return False

        return True

    cdef void _determine_changing_beam_params(self):
        cdef:
            Py_ssize_t i
            Py_ssize_t num_nodes = len(self.nodes)
            ConnectorWorkspace ws

        # re-set all beam parameter changing flags to false initially
        for i in range(num_nodes):
            self.trace[i].is_changing = False

        LOGGER.info("Flagging changing beam parameters.")
        # Prepare the forest for simulation by setting all the node_id attributes
        # and flag the corresponding self.trace entries as changing
        self._setup_trace_forest()

        # now tell each knm workspace whether it is changing or not
        # so that only changing scattering matrices get recomputed
        # from here on
        for ws in self.to_scatter_matrix_compute:
            if isinstance(ws, MirrorWorkspace):
                flag_changing_mirror_knm(<MirrorWorkspace>ws)
            elif isinstance(ws, BeamsplitterWorkspace):
                flag_changing_bs_knm(<BeamsplitterWorkspace>ws)
            elif isinstance(ws, LensWorkspace):
                flag_changing_lens_knm(<LensWorkspace>ws)
            elif isinstance(ws, ModulatorWorkspace):
                flag_changing_mod_knm(<ModulatorWorkspace>ws)
            elif isinstance(ws, IsolatorWorkspace):
                flag_changing_isol_knm(<IsolatorWorkspace>ws)

    cdef void _setup_trace_forest(self):
        cdef:
            Py_ssize_t tree_idx
            TraceTree tree

        for tree_idx in range(self.trace_forest.N_trees):
            tree = self.trace_forest.forest[tree_idx]
            self._setup_single_trace_tree(tree)

            # Also need to set the parent node_id as this will be used
            # in the beam tracing propagation routine
            if tree.parent is not None:
                self.trace_forest.forest[tree_idx] = tree.parent
                tree.parent.node_id = self.node_id(tree.parent.node)
                tree.parent.opp_node_id = self.node_id(tree.parent.node.opposite)

        if self.trace_forest.N_trees:
            LOGGER.info("Determined changing trace trees:%s", self.trace_forest.draw())

    cdef void _setup_single_trace_tree(self, TraceTree tree):
        cdef:
            TraceTree ltree = tree.left
            TraceTree rtree = tree.right

        tree.node_id = self.node_id(tree.node)
        tree.opp_node_id = self.node_id(tree.node.opposite)
        self.trace[tree.node_id].is_changing = True
        self.trace[tree.opp_node_id].is_changing = True

        if ltree is not None:
            self._setup_single_trace_tree(ltree)
        if rtree is not None:
            self._setup_single_trace_tree(rtree)

    @cython.initializedcheck(False)
    cdef void _propagate_trace(self, TraceTree tree):
        cdef:
            TraceTree ltree = tree.left
            TraceTree rtree = tree.right

            NodeBeamParam q1 = self.trace[tree.node_id]
            complex_t qx1 = q1.qx
            complex_t qy1 = q1.qy
            complex_t qx2, qy2

        if ltree is not None:
            qx2 = transform_q(tree.left_abcd_x, qx1, tree.nr, ltree.nr)
            qy2 = transform_q(tree.left_abcd_y, qy1, tree.nr, ltree.nr)

            self.trace[ltree.node_id].qx = qx2
            self.trace[ltree.node_id].qy = qy2
            if self.trace_forest.symmetric:
                self.trace[ltree.opp_node_id].qx = -conj(qx2)
                self.trace[ltree.opp_node_id].qy = -conj(qy2)

            self._propagate_trace(ltree)

        if rtree is not None:
            qx2 = transform_q(tree.right_abcd_x, qx1, tree.nr, rtree.nr)
            qy2 = transform_q(tree.right_abcd_y, qy1, tree.nr, rtree.nr)

            self.trace[rtree.node_id].qx = qx2
            self.trace[rtree.node_id].qy = qy2
            if self.trace_forest.symmetric:
                self.trace[rtree.opp_node_id].qx = -conj(qx2)
                self.trace[rtree.opp_node_id].qy = -conj(qy2)

            self._propagate_trace(rtree)

    cdef bint trace_beam(self):
        cdef:
            TraceTree tree
            Py_ssize_t tree_idx

            CavityWorkspace cav_ws
            bint source_is_cav
            double gx, gy

            complex_t qx_src, qy_src
            Py_ssize_t source_node_id, source_opp_node_id

            bint valid = not self.trace_forest.num_source_trees

        for tree_idx in range(self.trace_forest.N_trees):
            tree = self.trace_forest.forest[tree_idx]

            if tree.is_source:
                cav_ws = self.cavity_workspaces.get(tree.dependency)
                source_is_cav = cav_ws is not None
                if source_is_cav: # cavity source
                    if not cav_ws.is_stable:
                        gx = cav_ws.gx
                        gy = cav_ws.gy
                        if float_eq(gx, gy):
                            LOGGER.warning(
                                "Skipping beam traces from cavity %s as it is unstable "
                                "with g = %s",
                                tree.dependency.name,
                                gx,
                            )
                        else:
                            LOGGER.warning(
                                "Skipping beam traces from cavity %s as it is unstable "
                                "with gx = %s, gy = %s",
                                tree.dependency.name,
                                gx,
                                gy,
                            )

                        continue

                # TODO (sjr) If the above statement is triggered then I need to
                #            notify the dependent sub-trees that their dependency
                #            now has an invalid beam parameter
                #            -> not too sure what will happen currently but I suspect
                #               that the previous data point trace data will just be
                #               used for these external cavity tree traces; at worst
                #               though we may have UB occurring

                # If tree is a source and beam parameter is not None then
                # we have at least one valid dependency so the beam trace
                # is ok
                valid = True

                source_node_id = tree.node_id
                source_opp_node_id = tree.opp_node_id
                if not source_is_cav: # gauss command
                    qx_src = tree.dependency.qx
                    qy_src = tree.dependency.qy
                else:
                    qx_src = cav_ws.qx
                    qy_src = cav_ws.qy

                self.trace[source_node_id].qx = qx_src
                self.trace[source_node_id].qy = qy_src
                if self.trace_forest.symmetric:
                    self.trace[source_opp_node_id].qx = -conj(qx_src)
                    self.trace[source_opp_node_id].qy = -conj(qy_src)

            self._propagate_trace(tree)

        return valid

    cpdef _initialise_nodes(self):
        from finesse.components.node import NodeType

        self.num_nodes = len(self.nodes)
        self._c_node_info = <NodeInfoEntry*> calloc(self.num_nodes, sizeof(NodeInfoEntry))
        if not self._c_node_info:
            raise MemoryError()

        self.trace = <NodeBeamParam*> calloc(self.num_nodes, sizeof(NodeBeamParam))
        if not self.trace:
            raise MemoryError()

    cdef _fill_node_info(self):
        cdef:
            Py_ssize_t i, s_rhs_idx, s_f_idx, Nsm, Neq, Nhom, Nf
            NodeInfoEntry node_info_entry
            frequency_info_t *finfo_ptr = NULL
            FrequencyContainer ficnt

        Nhom = self.nhoms
        Nf = self.num_frequencies
        s_rhs_idx = 0
        s_f_idx = 0

        for i, n in enumerate(self.nodes.values()):
            if n.type is NodeType.OPTICAL:
                Neq = Nhom  # Number of equations in each submatrix
                Nsm = Nf    # Each frequency is a submatrix of HOMs
                finfo_ptr = &(self.frequency_info[0])
            elif n.type is NodeType.MECHANICAL:
                Nsm = self.mechanical_frequencies[n].size  # Number of mechanical frequencies
                if Nsm < 1:
                    raise Exception(f"Number of mechanical frequencies at {n} must be > 0")

                # Higher order mechanical modes at a particular frequency. This should probably
                # be kept as 1 mode per frequency, additional mechanical degrees of freedom should
                # be defined as a separate node in a port.
                ficnt = <FrequencyContainer>(self.mechanical_frequencies[n])
                Nsm = ficnt.size
                finfo_ptr = &(ficnt.frequency_info[0])
                Neq = 1
            elif n.type is NodeType.ELECTRICAL:
                ficnt = <FrequencyContainer>(self.electrical_frequencies[n])
                Nsm = ficnt.size
                finfo_ptr = &(ficnt.frequency_info[0])
                Neq = 1 # no higher order modes of electronics as far as I'm aware...
            else:
                raise Exception("Not handled")

            assert(finfo_ptr != NULL)
            #(index, RHS index, frequency index, num freqs, num HOM)
            node_info_entry = NodeInfoEntry(
                i,
                s_rhs_idx,
                s_f_idx,
                Nsm,
                Neq,
                finfo_ptr
            )
            self._c_node_info[i] = node_info_entry
            finfo_ptr = NULL

            if not self.is_audio:
                assert(n.type is NodeType.OPTICAL)
                if self.is_modal:
                    qx, qy = self.model.last_trace[n]
                    # NOTE set is_changing to True for all node beam params initially
                    #      so that initial scattering matrices get computed, these flags
                    #      will then be updated in _determine_changing_beam_params
                    self.trace[i] = NodeBeamParam(qx.q, qy.q, True)
                else:
                    self.trace[i] = NodeBeamParam(COMPLEX_0, COMPLEX_0, False)

            s_rhs_idx += Neq * Nsm  # Track how many equations we are going through
            s_f_idx   += Nsm  # keep track of how many frequencies*nodes

    cpdef _initialise_elements(self):
        from finesse.components import Connector, Cavity, Variable
        # Store all the edge owners we'll need to loop over and call fill on
        self._edge_owners = []
        # use set for unique edges
        for el in set(nx.get_edge_attributes(self.model.network, "owner").values()):
            self._edge_owners.append(el())

        # Store all the elements that might fill the RHS
        self._fill_rhs = []

        # TODO ddb - probably need to move away from lists as they aren't that fast to iterate
        # over. Maybe once we have all the lists filled we can covert them into some PyObject
        # memoryview
        self.workspaces = []
        self.variable_workspaces = []
        self.to_initial_fill = []
        self.to_refill = []
        self.to_rhs_fill = []
        self.to_rhs_refill = []
        self.to_qnoise_rhs_fill = []
        self.cavity_workspaces = {}
        self.to_scatter_matrix_compute = []

        # Get any callbacks for the elements in the model
        # tell the element that we have now built the model and it
        # should do some initialisations for running simulations
        for el in self.model.elements.values():
            if hasattr(el, "_fill_rhs") and self.is_matrix_sim:
                self._fill_rhs.append(el._fill_rhs)

            el._setup_changing_params()

            if isinstance(el, Connector):
                ws = el._get_workspace(self)
                if ws is None:
                    continue

                if self.is_modal:
                    # if the connector scatters modes then initialise the
                    # knm workspaces here and store the connector workspace
                    # in to_scatter_matrix_compute for future use
                    if self._initialise_knm_workspaces(ws):
                        self.to_scatter_matrix_compute.append(ws)
                self.workspaces.append(ws) # store all workspaces here

                if isinstance(ws, ConnectorWorkspace):
                    if ws.callback_flag & ConnectorCallbacks.FILL_MATRIX:
                        self.to_initial_fill.append(ws) # Initial fill all
                        if ws.refill:
                            self.to_refill.append(ws)

                    if ws.callback_flag & ConnectorCallbacks.FILL_RHS:
                        self.to_rhs_fill.append(ws)
                        if ws.refill:
                            self.to_rhs_refill.append(ws)

                    if ws.callback_flag & ConnectorCallbacks.FILL_QNOISE_RHS:
                        self.to_qnoise_rhs_fill.append(ws)

                elif ws is not None:
                    # None means the component doesn't want anything
                    # to do with this simulation
                    raise Exception("Unexpected workspace type")
            elif isinstance(el, Variable):
                ws = el._get_workspace(self)
                if ws is not None:
                    self.variable_workspaces.append(ws)
            elif isinstance(el, Cavity):
                self.cavity_workspaces[el] = el._get_workspace(self)

        # Compile cy_exprs for changing symbolics, these are stored
        # in ElementWorkspace.chprm_expr which is used for fast evaluating
        # of the changing symbolic expressions
        for ws in self.workspaces:
            ws.compile_cy_exprs(self)
            # Also compile the changing ABCD matrix elements, these are
            # stored in the relevant cy_expr** field of the associated
            # workspace -> note that the cy_expr* element is NULL for non
            # changing elements
            ws.compile_abcd_cy_exprs()
        for vws in self.variable_workspaces:
            ws.compile_cy_exprs(self)

        # refil gets hammered hard so lets stick it in a type array rather than a list
        self.num_to_refill = len(self.to_refill)
        self.ptr_to_refill = <PyObject**> malloc(self.num_to_refill * sizeof(PyObject*))
        if not self.ptr_to_refill:
            raise MemoryError()
        cdef int i
        for i in range(self.num_to_refill):
            self.ptr_to_refill[i] = <PyObject*>self.to_refill[i]

        self.num_to_rhs_refill = len(self.to_rhs_refill)
        self.ptr_to_rhs_refill = <PyObject**> malloc(self.num_to_rhs_refill * sizeof(PyObject*))
        if not self.ptr_to_rhs_refill:
            raise MemoryError()
        for i in range(self.num_to_rhs_refill):
            self.ptr_to_rhs_refill[i] = <PyObject*>self.to_rhs_refill[i]

        # print(self.name)
        # print("MATRIX")
        # print("to_refill", self.to_refill)
        # print("to_rhs_refill", self.to_rhs_refill)

    cpdef get_node_info(self, node):
        cdef int i
        if type(node) is str:
            i = self.nodes_idx[node]
        else:
            i = self.nodes_idx[node.full_name]
        cdef NodeInfoEntry ni = self._c_node_info[i]
        return {
            "index": ni.index,
            "rhs_index": ni.rhs_index,
            "freq_index": ni.freq_index,
            "nfreqs": ni.nfreqs,
            "nhoms": ni.nhoms,
        }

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

    cdef _init_frequency_info(self):
        self.frequency_map = {float(f.f) : f for f in self.frequencies}

        cdef Py_ssize_t i, j, cidx
        cdef FrequencyContainer fcnt

        for i in range(self.num_frequencies):
            self.frequency_info[i].f = <double>self.frequencies[i].f
            self.frequency_info[i].index = <Py_ssize_t>self.frequencies[i].index
            self.frequency_info[i].audio_order = <int>self.frequencies[i].audio_order

            if self.frequency_info[i].audio_order:
                cidx = <Py_ssize_t>self.frequencies[i].audio_carrier_index
                self.frequency_info[i].audio_carrier_index = cidx
                self.frequency_info[i].f_car = <double>self.DC.frequencies[cidx].f
                # Update carrier info so it knows about this sideband
                if self.frequency_info[i].audio_order == 1:
                    self.DC.frequency_info[cidx].audio_upper_index = <Py_ssize_t>self.frequencies[i].index
                elif self.frequency_info[i].audio_order == -1:
                    self.DC.frequency_info[cidx].audio_lower_index = <Py_ssize_t>self.frequencies[i].index
                else:
                    raise Exception("Unexpected")

        if self.is_audio:
            for i in range(len(self.unique_fcnt)):
                fcnt = self.unique_fcnt[i]
                for j in range(fcnt.size):
                    fcnt.frequency_info[j].f = <double>fcnt.frequencies[j].f
                    fcnt.frequency_info[j].index = <Py_ssize_t>fcnt.frequencies[j].index


    cdef _update_frequency_info(self):
        cdef Py_ssize_t i, j, cidx
        cdef FrequencyContainer fcnt

        for i in range(self.num_frequencies):
            self.frequency_info[i].f = <double>self.frequencies[i].f

            if self.frequency_info[i].audio_order and self.DC.any_frequencies_changing:
                cidx = <Py_ssize_t>self.frequencies[i].audio_carrier_index
                self.frequency_info[i].f_car = <double>self.DC.frequencies[cidx].f

        if self.is_audio:
            for i in range(len(self.unique_fcnt)):
                fcnt = self.unique_fcnt[i]
                for j in range(fcnt.size):
                    fcnt.frequency_info[j].f = <double>fcnt.frequencies[j].f

    cpdef _clear_workspace(self):
        if self.to_scatter_matrix_compute is not None:
            for ws in self.to_scatter_matrix_compute:
                if isinstance(ws, MirrorWorkspace):
                    free_mirror_knm_ws(<MirrorWorkspace>ws)
                elif isinstance(ws, BeamsplitterWorkspace):
                    free_bs_knm_ws(<BeamsplitterWorkspace>ws)
                elif isinstance(ws, LensWorkspace):
                    free_lens_knm_ws(<LensWorkspace>ws)
                elif isinstance(ws, ModulatorWorkspace):
                    free_mod_knm_ws(<ModulatorWorkspace>ws)
                elif isinstance(ws, IsolatorWorkspace):
                    free_isol_knm_ws(<IsolatorWorkspace>ws)
            self.to_scatter_matrix_compute.clear()

        if self.trace_forest:
            self.trace_forest.clear()
        if self.cavity_workspaces is not None:
            self.cavity_workspaces.clear()
        if self.workspaces is not None:
            self.workspaces.clear()
        if self.variable_workspaces is not None:
            self.variable_workspaces.clear()
        if self.to_initial_fill is not None:
            self.to_initial_fill.clear()
        if self.to_refill is not None:
            self.to_refill.clear()
        if self.to_rhs_fill is not None:
            self.to_rhs_fill.clear()
        if self.to_rhs_refill is not None:
            self.to_rhs_refill.clear()

    cdef void set_source_fast(self, Py_ssize_t node_id, Py_ssize_t freq_idx, Py_ssize_t hom_idx, complex_t value, unicode rhs_key=None):
        raise NotImplementedError()

    cdef void set_source_fast_2(self, Py_ssize_t rhs_idx, complex_t value):
        raise NotImplementedError()

    def __copy__(self):
        raise Exception("Simulation objects can not be copied")

    def __deepcopy__(self, memo):
        raise Exception("Simulation objects can not be deepcopied")
