from finesse.cmatrix cimport SubCCSView, SubCCSView1DArray
from finesse.knm cimport KnmMatrix
from finesse.cmath cimport complex_t
from finesse.simulations.base cimport frequency_info_t, ModelData
from finesse.simulations cimport BaseSimulation
from finesse.components.matrixfill cimport ConnectorWorkspace, BaseCValues

from cpython.ref cimport PyObject

import numpy as np
cimport numpy as np

cdef struct space_connections:
    PyObject** P1i_P2o
    PyObject** P2i_P1o # 1D array of SubCCSViews


cdef class SpaceConnections:
    cdef public:
        int P1i_P2o_idx
        int P2i_P1o_idx
        int SIGPHS_P1o_idx
        int SIGPHS_P2o_idx
    cdef readonly:
        SubCCSView1DArray P1i_P2o
        SubCCSView1DArray P2i_P1o
        SubCCSView1DArray SIGPHS_P1o
        SubCCSView1DArray SIGPHS_P2o
    cdef:
        space_connections ptrs


cdef class SpaceValues(BaseCValues):
    cdef public:
        double L
        double nr
        double gouy_x
        double gouy_y


cdef class SpaceWorkspace(ConnectorWorkspace):
    cdef public:
        double lambda0
        # TODO (sjr) move this to ModelData
        bint zero_tem00_gouy
        double EPSILON0_C

        # Indices (in sim._c_node_info and sim.trace) of nodes
        Py_ssize_t P1i_id
        Py_ssize_t P1o_id
        Py_ssize_t P2i_id
        Py_ssize_t P2o_id

        # ABCD matrix views
        double[:, ::1] abcd
    cdef:
        SpaceConnections sc
        SpaceValues sv

        np.ndarray a
        complex_t* couplings


cdef object c_space_fill(ConnectorWorkspace cws)

cdef void set_gouy_phase(SpaceWorkspace ws)
