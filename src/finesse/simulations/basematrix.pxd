from finesse.simulations.base cimport BaseSimulation, NodeInfoEntry, FrequencyContainer, frequency_info_t
from finesse.cmatrix cimport CCSMatrix
from finesse.cymath cimport complex_t


cdef class MatrixSystemSolver:
    cdef:
        public dict _submatrices
        Py_ssize_t num_nodes
        readonly dict nodes
        readonly dict nodes_idx
        NodeInfoEntry* _c_node_info
        readonly FrequencyContainer optical_frequencies
        readonly int nhoms
        const complex_t[::1] out_view

    cdef initial_fill(self)
    cdef refill(self)
    cdef clear_rhs(self)
    cdef fill_rhs(self)
    cdef solve(self)

    cdef get_node_matrix_params(self, node, Py_ssize_t *Ns, Py_ssize_t *Nf, frequency_info_t** fptr)
    cpdef fill_node_info(self)
    cdef update_frequency_info(self)

    cpdef Py_ssize_t findex(self, object node, Py_ssize_t freq)
    cdef Py_ssize_t findex_fast(self, Py_ssize_t node_id, Py_ssize_t freq) nogil

    cpdef Py_ssize_t field(self, object node, Py_ssize_t freq=?, Py_ssize_t hom=?)
    cdef Py_ssize_t field_fast(self, Py_ssize_t node_id, Py_ssize_t freq=?, Py_ssize_t hom=?) nogil
    cdef inline Py_ssize_t field_fast_2(
        self,
        Py_ssize_t node_rhs_idx,
        Py_ssize_t num_hom,
        Py_ssize_t freq,
        Py_ssize_t hom
    ) nogil

    cpdef complex_t get_out(self, object node, Py_ssize_t freq=?, Py_ssize_t hom=?)
    cdef complex_t get_out_fast(self, Py_ssize_t node_id, Py_ssize_t freq=?, Py_ssize_t hom=?) nogil

    cdef void set_source_fast(self, Py_ssize_t node_id, Py_ssize_t freq_idx, Py_ssize_t hom_idx, complex_t value)
    cdef void set_source_fast_2(self, Py_ssize_t rhs_idx, complex_t value)

    cpdef Py_ssize_t node_id(self, object node)
    cpdef get_node_info(self, name)


cdef class SignalMatrixSystemSolver(MatrixSystemSolver):
    cdef:
        readonly dict mechanical_frequencies
        readonly dict electrical_frequencies
        readonly tuple unique_fcnt # Unique frequency containers for mech/elec


cdef class CarrierSignalMatrixSimulation(BaseSimulation):
    cdef:
        readonly MatrixSystemSolver carrier
        readonly MatrixSystemSolver signal
        readonly bint compute_signals
        public list workspaces
        public list variable_workspaces
        list to_initial_fill
        list to_refill
        PyObject** ptr_to_refill
        int num_to_refill

        list to_rhs_fill
        list to_rhs_refill
        PyObject** ptr_to_rhs_refill
        int num_to_rhs_refill

        public dict cavity_workspaces

        # List of workspaces for components which scatter modes
        list to_scatter_matrix_compute

cdef class BaseMatrixSimulation(BaseSimulation):
    cdef:
        CCSMatrix _M
