from libc.stdlib cimport free, calloc

from finesse.cmatrix cimport SubCCSView1DArray
from finesse.knm cimport KnmMatrix, KnmWorkspace
from finesse.components.workspace cimport ConnectorWorkspace
from finesse.element cimport BaseCValues
from finesse.simulations.base cimport BaseSimulation

from finesse.cyexpr cimport (
    cy_expr,
    cy_expr_new,
    cy_expr_init,
    cy_expr_free,
    cy_expr_eval,
)

from cpython.ref cimport PyObject


cdef class LensValues(BaseCValues):
    cdef public:
        double f


cdef struct lens_connections:
    PyObject** P1i_P2o
    PyObject** P2i_P1o


cdef class LensConnections:
    cdef public:
        int P1i_P2o_idx
        int P2i_P1o_idx
    cdef readonly:
        SubCCSView1DArray P1i_P2o
        SubCCSView1DArray P2i_P1o
    cdef:
        lens_connections conn_ptrs


cdef class LensWorkspace(ConnectorWorkspace):
    cdef public:
        KnmMatrix K12
        KnmMatrix K21

        # Refractive indices of adjacent spaces
        double nr1
        double nr2

        # NOTE (sjr) x, y give same matrices currently but leaving as is for now
        #            in case we add support for astigmatic lenses
        # ABCD matrix views
        double[:, ::1] abcd_p1p2_x
        double[:, ::1] abcd_p1p2_y
        double[:, ::1] abcd_p2p1_x
        double[:, ::1] abcd_p2p1_y
    cdef:
        LensValues lv
        LensConnections lc

        # Indices (in sim._c_node_info and sim.trace) of nodes
        Py_ssize_t P1i_id
        Py_ssize_t P1o_id
        Py_ssize_t P2i_id
        Py_ssize_t P2o_id

        # Changing expressions of each ABCD matrix
        cy_expr** sym_abcd_p1p2_x
        cy_expr** sym_abcd_p1p2_y
        cy_expr** sym_abcd_p2p1_x
        cy_expr** sym_abcd_p2p1_y

        KnmWorkspace K12_ws_x
        KnmWorkspace K12_ws_y
        KnmWorkspace K21_ws_x
        KnmWorkspace K21_ws_y

    cpdef compile_abcd_cy_exprs(self)
    cpdef update_parameter_values(self)


cdef void initialise_knm_workspaces(LensWorkspace ws) nogil
cdef void free_knm_workspaces(LensWorkspace ws) nogil
cdef void flag_changing_knm_workspaces(LensWorkspace ws)
cdef void update_changing_knm_workspaces(LensWorkspace ws) nogil
cdef void compute_scattering_matrices(LensWorkspace ws)
