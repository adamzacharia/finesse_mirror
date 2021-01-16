from finesse.cmatrix cimport SubCCSView, SubCCSView1DArray, SubCCSView2DArray
from finesse.knm cimport KnmMatrix
from finesse.cymath cimport complex_t
from finesse.simulations.base cimport ModelData
from finesse.frequency cimport frequency_info_t
from finesse.simulations cimport BaseSimulation
from finesse.components.workspace cimport ConnectorWorkspace, FillFuncWrapper
from finesse.element cimport BaseCValues

from finesse.cyexpr cimport (
    cy_expr,
    cy_expr_new,
    cy_expr_init,
    cy_expr_free,
    cy_expr_eval,
)

from cpython.ref cimport PyObject

import numpy as np
cimport numpy as np

cdef struct space_optical_connections:
    # 1D array of SubCCSViews
    PyObject** P1i_P2o
    PyObject** P2i_P1o 

cdef struct space_signal_connections:
    # 2D array of SubCCSViews
    PyObject*** SIGPHS_P1o
    PyObject*** SIGPHS_P2o


cdef class SpaceOpticalConnections:
    cdef public:
        int P1i_P2o_idx
        int P2i_P1o_idx
    cdef readonly:
        SubCCSView1DArray P1i_P2o
        SubCCSView1DArray P2i_P1o
    cdef:
        space_optical_connections ptrs

cdef class SpaceSignalConnections:
    cdef public:
        int SIGPHS_P1o_idx
        int SIGPHS_P2o_idx
    cdef readonly:
        SubCCSView2DArray SIGPHS_P1o
        SubCCSView2DArray SIGPHS_P2o
    cdef:
        space_signal_connections ptrs


cdef class SpaceValues(BaseCValues):
    cdef public:
        double L
        double nr
        double gouy_x
        double gouy_y


cdef class SpaceWorkspace(ConnectorWorkspace):
    cdef public:
        # Indices (in sim._c_node_info and sim.trace) of nodes
        Py_ssize_t P1i_id
        Py_ssize_t P1o_id
        Py_ssize_t P2i_id
        Py_ssize_t P2o_id

        # ABCD matrix view (note same for all couplings)
        double[:, ::1] abcd
    cdef:
        SpaceOpticalConnections sco
        SpaceSignalConnections scs
        SpaceValues sv

        # Only element B of ABCD matrix can change, store pointer
        # to compiled changing expression for this element here
        cy_expr* sym_abcd_B

        complex_t* couplings

    cpdef compile_abcd_cy_exprs(self)
    cpdef update_parameter_values(self)


cdef object c_space_carrier_fill(ConnectorWorkspace cws)

cdef int set_gouy_phase(SpaceWorkspace ws) except -1
