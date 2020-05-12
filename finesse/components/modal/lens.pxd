from finesse.cmatrix cimport SubCCSView1DArray
from finesse.knm cimport KnmMatrix
from finesse.components.matrixfill cimport ConnectorWorkspace, BaseCValues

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
