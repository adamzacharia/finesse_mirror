from finesse.cmatrix cimport SubCCSView, SubCCSView1DArray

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

cdef class LaserWorkspace(ConnectorWorkspace):
    cdef public:
        np.ndarray Is
        object fsrc
