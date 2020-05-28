from finesse.cmatrix cimport SubCCSView, SubCCSView1DArray, SubCCSView2DArray
from finesse.knm cimport KnmMatrix, KnmWorkspace
from finesse.cymath cimport complex_t
from finesse.simulations.base cimport frequency_info_t, ModelData
from finesse.simulations cimport BaseSimulation
from finesse.components.matrixfill cimport ConnectorWorkspace, BaseCValues

from cpython.ref cimport PyObject

import numpy as np
cimport numpy as np

cdef class MirrorValues(BaseCValues):
    cdef public:
        double R
        double T
        double L
        double phi
        double Rcx
        double Rcy
        double xbeta
        double ybeta

cdef struct mirror_connections:
    PyObject** P1i_P1o
    PyObject** P1i_P2o
    PyObject** P2i_P1o
    PyObject** P2i_P2o

    PyObject*** SIGPHS_Z
    PyObject*** P1i_Z
    PyObject*** P1o_Z
    PyObject*** P2i_Z
    PyObject*** P2o_Z
    PyObject*** Z_P1o
    PyObject*** Z_P2o

cdef class MirrorConnections:
    cdef public:
        int P1i_P1o_idx
        int P2i_P2o_idx
        int P1i_P2o_idx
        int P2i_P1o_idx
        int SIGPHS_P1o_idx
        int SIGPHS_P2o_idx
        int SIGPHS_Z_idx
        int P1i_Z_idx, P2i_Z_idx, P1o_Z_idx, P2o_Z_idx
        int Z_P1o_idx, Z_P2o_idx

    cdef readonly:
        SubCCSView1DArray P1i_P1o
        SubCCSView1DArray P2i_P2o
        SubCCSView1DArray P1i_P2o
        SubCCSView1DArray P2i_P1o
        SubCCSView2DArray SIGPHS_Z
        SubCCSView2DArray P1i_Z
        SubCCSView2DArray P1o_Z
        SubCCSView2DArray P2i_Z
        SubCCSView2DArray P2o_Z
        SubCCSView2DArray Z_P1o
        SubCCSView2DArray Z_P2o
    cdef:
        mirror_connections conn_ptrs

cdef class MirrorWorkspace(ConnectorWorkspace):
    cdef public:
        double f0
        double k0
        complex_t field_to_long
        complex_t long_to_field
        int audio_fill_mode
        KnmMatrix K11
        KnmMatrix K12
        KnmMatrix K21
        KnmMatrix K22
        double[::1] K11_loss
        double[::1] K12_loss
        double[::1] K21_loss
        double[::1] K22_loss
        dict knm_matrices
        Py_ssize_t car_p1o_rhs_idx, car_p1i_rhs_idx
        Py_ssize_t car_p2o_rhs_idx, car_p2i_rhs_idx
        Py_ssize_t car_p_num_hom

        # Refractive indices of adjacent spaces
        double nr1
        double nr2

        # ABCD matrix views
        # -> reflection
        double[:, ::1] abcd_p1p1_x
        double[:, ::1] abcd_p1p1_y
        double[:, ::1] abcd_p2p2_x
        double[:, ::1] abcd_p2p2_y
        # -> transmission
        double[:, ::1] abcd_p1p2_x
        double[:, ::1] abcd_p1p2_y
        double[:, ::1] abcd_p2p1_x
        double[:, ::1] abcd_p2p1_y
    cdef:
        MirrorValues mv
        MirrorConnections mc

        # Indices (in sim._c_node_info and sim.trace) of nodes
        Py_ssize_t P1i_id
        Py_ssize_t P1o_id
        Py_ssize_t P2i_id
        Py_ssize_t P2o_id

        KnmWorkspace K11_ws_x
        KnmWorkspace K11_ws_y
        KnmWorkspace K22_ws_x
        KnmWorkspace K22_ws_y

        KnmWorkspace K12_ws_x
        KnmWorkspace K12_ws_y
        KnmWorkspace K21_ws_x
        KnmWorkspace K21_ws_y


cdef void initialise_knm_workspaces(MirrorWorkspace ws) nogil
cdef void free_knm_workspaces(MirrorWorkspace ws) nogil
cdef void flag_changing_knm_workspaces(MirrorWorkspace ws)
cdef void update_changing_knm_workspaces(MirrorWorkspace ws) nogil
cdef void compute_scattering_matrices(MirrorWorkspace ws)
