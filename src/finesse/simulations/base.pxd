cimport numpy as np
from finesse.cymath cimport complex_t
from finesse.components.workspace cimport ConnectorWorkspace
from finesse.tracing.ctracer cimport TraceForest, TraceTree

from cpython.ref cimport PyObject

cdef struct frequency_info:
    double f
    double f_car
    Py_ssize_t index
    Py_ssize_t audio_order
    Py_ssize_t audio_carrier_index
    Py_ssize_t audio_lower_index
    Py_ssize_t audio_upper_index

ctypedef frequency_info frequency_info_t


cdef class FrequencyContainer:
    cdef readonly:
        Py_ssize_t size
        tuple frequencies
        frequency_info_t[::1] frequency_info


cdef struct NodeInfoEntry:
    Py_ssize_t index
    Py_ssize_t rhs_index
    Py_ssize_t freq_index
    Py_ssize_t nfreqs # number of frequencies
    Py_ssize_t nhoms # number of HOMs
    frequency_info_t *frequencies # Frequencies present at this node, size nfreqs


cdef struct NodeBeamParam:
    complex_t qx
    complex_t qy
    bint is_changing


cdef class ModelData:
    cdef readonly:
        double UNIT_VACUUM
        double EPSILON0_C, lambda0
        double f0, k0
        int num_HOMs
        int[:, ::1] homs_view
        int maxtem
        double fsig
        double x_scale
        bint zero_K00 # should phase of k0000 coefficients be zeroed
        bint zero_tem00_gouy # should Gouy phase of TEM00 be zeroed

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

        readonly bint is_audio
        readonly bint is_modal
        readonly bint any_frequencies_changing

        # Optical frequencies
        # TODO ddb - refactor to optical_frequencies at some point
        np.ndarray _input_frequencies
        readonly frequency_info_t[:] frequency_info
        readonly tuple frequencies
        readonly int num_frequencies
        readonly dict frequency_map
        readonly tuple unique_fcnt # Unique frequency containers for mech/elec

        readonly dict mechanical_frequencies
        readonly dict electrical_frequencies
        readonly dict noise_sources

        # mode indices only ever need to be indexed or iterated over
        # so make it a readonly memoryview on the models' homs array
        readonly int[:, ::1] homs_view
        readonly int nhoms

        # the beam trace results
        NodeBeamParam* trace
        # forest of changing trace trees
        readonly TraceForest trace_forest
        # flag indicating whether to retrace (true means
        # determined automatically by TraceForest code)
        bint retrace

        tuple _components
        tuple _detectors

        public dict _submatrices
        public dict _noise_submatrices
        type _submatrix_type

        Py_ssize_t num_nodes
        readonly dict nodes
        readonly dict nodes_idx
        NodeInfoEntry* _c_node_info

        #public np.ndarray out
        const complex_t[::1] out_view

        public list _edge_owners
        list _fill_rhs
        list _set_gouy_phases

        public list workspaces
        public list variable_workspaces
        list to_initial_fill
        list to_refill
        PyObject** ptr_to_refill
        int num_to_refill

        list to_rhs_fill
        list to_noise_fill
        list to_rhs_refill
        list to_noise_refill
        PyObject** ptr_to_rhs_refill
        int num_to_rhs_refill

        public dict cavity_workspaces

        # List of workspaces for components which scatter modes
        list to_scatter_matrix_compute

        readonly ModelData model_data
        public BaseSimulation DC
        object __weakref__

    cdef _initialise_submatrices(self)
    cdef _initialise_noise_submatrices(self)

    cpdef get_node_info(self, name)

    cpdef Py_ssize_t findex(self, object node, Py_ssize_t freq)
    cdef Py_ssize_t findex_fast(self, Py_ssize_t node_id, Py_ssize_t freq) nogil

    cpdef Py_ssize_t field(self, object node, Py_ssize_t freq=?, Py_ssize_t hom=?)
    cdef Py_ssize_t field_fast(self, Py_ssize_t node_id, Py_ssize_t freq=?, Py_ssize_t hom=?) nogil
    cdef inline Py_ssize_t field_fast_2(
        self,
        Py_ssize_t node_rhs_idx,
        Py_ssize_t num_hom,
        Py_ssize_t freq,
        Py_ssize_t hom) nogil

    cpdef complex_t get_DC_out(self, object node, Py_ssize_t freq=?, Py_ssize_t hom=?)
    cdef complex_t get_DC_out_fast(self, Py_ssize_t node_id, Py_ssize_t freq=?, Py_ssize_t hom=?) nogil
    cpdef complex_t get_key_out(self, unicode rhs_key, object node, Py_ssize_t freq=?, Py_ssize_t hom=?)
    cdef complex_t get_key_out_fast(self, unicode rhs_key, Py_ssize_t node_id, Py_ssize_t freq=?, Py_ssize_t hom=?)

    cpdef Py_ssize_t node_id(self, object node)

    cpdef int modal_update(self) except -1

    cpdef component_edge_get(self, object comp, unicode edgestr, object f1, object f2)

    cdef solve(self)
    cdef solve_noises(self)
    cdef _clear_rhs(self)
    cdef initial_fill(self)
    cdef refill(self)
    cdef fill_rhs(self)
    cdef fill_noise_inputs(self)

    cdef void update_all_parameter_values(self)

    cdef void update_cavities(self)
    cdef void compute_knm_matrices(self)
    cdef int set_gouy_phases(self) except -1

    cpdef int run(self, bint clear_fill_rhs) except -1

    cpdef _initialise_frequencies(self)
    cpdef _initialise_noise_sources(self)

    cdef void _determine_changing_beam_params(self)
    # TODO (sjr) Would prefer to have the below methods in finesse.tracing.ctracer
    #            (see commented out blocks there) but circular import nonsense
    #            prevents that right now
    cdef void _setup_trace_forest(self)
    cdef void _setup_single_trace_tree(self, TraceTree tree)
    cdef void _propagate_trace(self, TraceTree tree)
    cdef bint trace_beam(self)

    cdef _fill_node_info(self)
    cpdef _initialise_nodes(self)
    cpdef _initialise_elements(self)
    cdef _init_frequency_info(self)
    cdef _update_frequency_info(self)
    cpdef _clear_workspace(self)
    cdef void set_source_fast(self, Py_ssize_t node_id, Py_ssize_t freq_idx, Py_ssize_t hom_idx, complex_t value, unicode rhs_key=?)
    cpdef void set_source_fast_2(self, Py_ssize_t rhs_idx, complex_t value, unicode rhs_key=?)
