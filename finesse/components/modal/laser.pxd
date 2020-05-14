from finesse.cmatrix cimport SubCCSView, SubCCSView1DArray
from finesse.knm cimport KnmMatrix
from finesse.cmath cimport complex_t
from finesse.simulations.base cimport frequency_info_t, ModelData
from finesse.simulations cimport BaseSimulation
from finesse.components.matrixfill cimport ConnectorWorkspace, BaseCValues, FillFuncWrapper
from finesse.cmath.cmath cimport conj, cexp, complex_t

import numpy as np
cimport numpy as np
from cpython.ref cimport PyObject

cdef struct laser_connections:
    # 1D array of SubCCSViews
    PyObject** SIGAMP_P1o
    PyObject** SIGFRQ_P1o
    PyObject** SIGPHS_P1o


cdef class LaserConnections:
    cdef public:
        int SIGAMP_P1o_idx
        int SIGFRQ_P1o_idx
        int SIGPHS_P1o_idx

    cdef readonly:
        SubCCSView1DArray SIGAMP_P1o
        SubCCSView1DArray SIGFRQ_P1o
        SubCCSView1DArray SIGPHS_P1o
    cdef:
        laser_connections ptrs


cdef class LaserValues(BaseCValues):
    cdef public:
        double P
        double phase
        double f


cdef class LaserWorkspace(ConnectorWorkspace):
    cdef public:
        np.ndarray Is
        Py_ssize_t fsrc_car_idx
        Py_ssize_t fcar_sig_sb_idx[2]
        complex_t[::1] power_coeffs # length sim.model_data.num_HOMs
        Py_ssize_t node_id
        LaserValues v
        LaserConnections lc
        complex_t PIj_2

        # Indices (in sim._c_node_info and sim.trace) of nodes
        Py_ssize_t P1i_id
        Py_ssize_t P1o_id


cdef object c_laser_fill_rhs(ConnectorWorkspace cws)

cdef void set_tem_gouy_phases(LaserWorkspace ws)
