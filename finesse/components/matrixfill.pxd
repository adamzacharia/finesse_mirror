from finesse.cmatrix cimport SubCCSView, SubCCSView1DArray
from finesse.knm cimport KnmMatrix

import numpy as np
cimport numpy as np

cdef class ConnectorWorkspace:
    cdef:
        public int owner_id
        public object connections

cdef class SpaceConnections:
    cdef public:
        int P1i_P2o_idx
        int P2i_P1o_idx
        int SIGPHS_P1o_idx
        int SIGPHS_P2o_idx

        SubCCSView1DArray P1i_P2o
        SubCCSView1DArray P2i_P1o
        SubCCSView1DArray SIGPHS_P1o
        SubCCSView1DArray SIGPHS_P2o

cdef class SpaceWorkspace(ConnectorWorkspace):
    cdef:
        SpaceConnections sc

cdef class MirrorValues:
    cdef public:
        double R, T, phi, Rcx, Rcy, xbeta, ybeta

cdef class MirrorConnections:
    cdef public:
        int P1i_P1o_idx
        int P2i_P2o_idx
        int P1i_P2o_idx
        int P2i_P1o_idx
        int SIGPHS_P1o_idx
        int SIGPHS_P2o_idx

        SubCCSView1DArray P1i_P1o
        SubCCSView1DArray P2i_P2o
        SubCCSView1DArray P1i_P2o
        SubCCSView1DArray P2i_P1o
        SubCCSView1DArray SIGPHS_Z
        SubCCSView1DArray P1i_Z
        SubCCSView1DArray P1o_Z
        SubCCSView1DArray P2i_Z
        SubCCSView1DArray P2o_Z
        SubCCSView1DArray Z_P1o
        SubCCSView1DArray Z_P2o

cdef class MirrorWorkspace(ConnectorWorkspace):
    cdef public:
        np.ndarray Is
        KnmMatrix K11
        KnmMatrix K12
        KnmMatrix K21
        KnmMatrix K22
        np.ndarray K11_loss
        np.ndarray K12_loss
        np.ndarray K21_loss
        np.ndarray K22_loss
        dict knm_matrices
        dict knm_losses
        dict _prev_bh
    cdef:
        MirrorConnections mc


cdef class LaserWorkspace(ConnectorWorkspace):
    cdef public:
        np.ndarray Is
        object fsrc
