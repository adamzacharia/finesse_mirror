from finesse.cmatrix cimport SubCCSView1DArray, SubCCSView2DArray
from finesse.knm cimport KnmMatrix, KnmWorkspace
from finesse.components.workspace cimport ConnectorWorkspace
from finesse.element cimport BaseCValues
from finesse.simulations.basematrix cimport MatrixSystemSolver, CarrierSignalMatrixSimulation
from finesse.components.modal.workspace cimport KnmConnectorWorkspace

from cpython.ref cimport PyObject


cdef class IsolatorValues(BaseCValues):
    cdef public:
        double S


cdef struct isolator_connections:
    PyObject** P1i_P2o
    PyObject** P2i_P1o


cdef struct isolator_noise_sources:
    PyObject*** P1i
    PyObject*** P2i


cdef class IsolatorConnections:
    cdef public:
        int P1i_P2o_idx
        int P2i_P1o_idx
    cdef readonly:
        SubCCSView1DArray P1i_P2o
        SubCCSView1DArray P2i_P1o
    cdef:
        isolator_connections conn_ptrs


cdef class IsolatorNoiseSources:
    cdef readonly:
        SubCCSView2DArray P1i
        SubCCSView2DArray P2i
    cdef:
        isolator_noise_sources ptrs


cdef class IsolatorWorkspace(KnmConnectorWorkspace):
    cdef public:
        # Complete scattering matrices for each propagation direction
        KnmMatrix K12
        KnmMatrix K21

        # Refractive indices of adjacent spaces
        double nr1
        double nr2

    cdef:
        IsolatorValues iv
        IsolatorConnections icc
        IsolatorConnections ics
        IsolatorNoiseSources ns

        # Indices (in sim._c_node_info and sim.trace) of nodes
        Py_ssize_t P1i_id
        Py_ssize_t P1o_id
        Py_ssize_t P2i_id
        Py_ssize_t P2o_id

        KnmWorkspace K12_ws_x
        KnmWorkspace K12_ws_y
        KnmWorkspace K21_ws_x
        KnmWorkspace K21_ws_y


    cdef void initialise_knm_workspaces(self) nogil
    cdef void free_knm_workspaces(self) nogil
    cdef void flag_changing_knm_workspaces(self)
    cdef void update_changing_knm_workspaces(self) nogil
    cdef void compute_scattering_matrices(self)
