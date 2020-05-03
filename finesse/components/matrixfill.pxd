from finesse.cmatrix cimport SubCCSView, SubCCSView1DArray
from finesse.knm cimport KnmMatrix
from finesse.cmath cimport complex_t
from finesse.simulations.base cimport frequency_info_t, ModelData
from finesse.simulations cimport BaseSimulation

from cpython.ref cimport PyObject

import numpy as np
cimport numpy as np

ctypedef object (*fptr_c_fill)(Workspace)
ctypedef object (*fptr_c_output)(DetectorWorkspace)

cpdef enum ConnectorCallbacks:
    FILL_MATRIX = 1,
    FILL_RHS = 2

cpdef enum ConnectionSetting:
    DISABLED = 0,
    DIAGONAL = 1,
    MATRIX = 2

cdef class FillFuncWrapper:
    cdef fptr_c_fill func
    @staticmethod
    cdef FillFuncWrapper make_from_ptr(fptr_c_fill f)

cdef class OutputFuncWrapper:
    cdef fptr_c_output func
    @staticmethod
    cdef OutputFuncWrapper make_from_ptr(fptr_c_output f)

cdef class ElementWorkspace:
    cdef:
        readonly object owner # Model element that owns this workspace
        public int owner_id # Owner's id for this particular simualation
        readonly object values
        bint is_c_values
        type type_c_values
        int num_changing_parameters
        PyObject** chprm
        double** chprm_target
        PyObject** chprm_lambda # PyObject*[num_changing_parameters]
        bint first

    cpdef update_parameter_values(self)

cdef class DetectorWorkspace(ElementWorkspace):
    cdef:
        OutputFuncWrapper fn_c  # C output function
        object fn_py  # Python output function
        readonly BaseSimulation[:] sims
        np.flatiter flatiter

    cdef get_output(self)

cdef class ConnectorWorkspace(ElementWorkspace):
    cdef:
        readonly object connections
        FillFuncWrapper fn_c  # C fill function
        object fn_py  # Python fill function
        FillFuncWrapper fn_rhs_c  # C fill function
        object fn_rhs_py  # Python fill function
        readonly bint refill # Should this matrix be refilled continuously
        readonly BaseSimulation sim
        readonly ConnectorCallbacks callback_flag
        readonly dict connection_settings

cdef class BaseCValues:
    cdef:
        Py_ssize_t N
        double **ptr
        tuple params
    cdef setup(self, tuple params, Py_ssize_t data_size, double** data_start)
    cdef get_param_ptr(self, unicode name, double**ptr)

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
    cdef:
        SpaceConnections sc
        public double lambda0
        public bint zero_tem00_gouy
        public double EPSILON0_C
        np.ndarray a
        complex_t* couplings
        SpaceValues sv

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
        dict power_coeffs
        Py_ssize_t node_id
        LaserValues v
        LaserConnections lc
        complex_t PIj_2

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
        double mass
        double signal_gain

cdef struct mirror_connections:
    PyObject** P1i_P1o
    PyObject** P1i_P2o
    PyObject** P2i_P1o
    PyObject** P2i_P2o

    PyObject** SIGPHS_Z
    PyObject** P1i_Z
    PyObject** P1o_Z
    PyObject** P2i_Z
    PyObject** P2o_Z
    PyObject** Z_P1o
    PyObject** Z_P2o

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
        SubCCSView1DArray SIGPHS_Z
        SubCCSView1DArray P1i_Z
        SubCCSView1DArray P1o_Z
        SubCCSView1DArray P2i_Z
        SubCCSView1DArray P2o_Z
        SubCCSView1DArray Z_P1o
        SubCCSView1DArray Z_P2o
    cdef:
        mirror_connections conn_ptrs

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
        Py_ssize_t p1o_rhs_idx, p1i_rhs_idx
        Py_ssize_t p2o_rhs_idx, p2i_rhs_idx
        Py_ssize_t p_num_hom
    cdef:
        MirrorValues mv
        MirrorConnections mc

cdef class BeamsplitterConnections:
    cdef public:
        Py_ssize_t P1i_P2o_idx
        Py_ssize_t P2i_P1o_idx
        Py_ssize_t P3i_P4o_idx
        Py_ssize_t P4i_P3o_idx
        Py_ssize_t P1i_P3o_idx
        Py_ssize_t P3i_P1o_idx
        Py_ssize_t P2i_P4o_idx
        Py_ssize_t P4i_P2o_idx
        Py_ssize_t SIGPHS_Z_idx
        Py_ssize_t P1i_Z_idx
        Py_ssize_t P1o_Z_idx
        Py_ssize_t P2i_Z_idx
        Py_ssize_t P2o_Z_idx
        Py_ssize_t P3i_Z_idx
        Py_ssize_t P3o_Z_idx
        Py_ssize_t P4i_Z_idx
        Py_ssize_t P4o_Z_idx
        Py_ssize_t Z_P1o_idx
        Py_ssize_t Z_P2o_idx
        Py_ssize_t Z_P3o_idx
        Py_ssize_t Z_P4o_idx

        SubCCSView1DArray P1i_P2o
        SubCCSView1DArray P2i_P1o
        SubCCSView1DArray P3i_P4o
        SubCCSView1DArray P4i_P3o
        SubCCSView1DArray P1i_P3o
        SubCCSView1DArray P3i_P1o
        SubCCSView1DArray P2i_P4o
        SubCCSView1DArray P4i_P2o

        SubCCSView1DArray SIGPHS_Z
        SubCCSView1DArray P1i_Z
        SubCCSView1DArray P1o_Z
        SubCCSView1DArray P2i_Z
        SubCCSView1DArray P2o_Z
        SubCCSView1DArray P3i_Z
        SubCCSView1DArray P3o_Z
        SubCCSView1DArray P4i_Z
        SubCCSView1DArray P4o_Z
        SubCCSView1DArray Z_P1o
        SubCCSView1DArray Z_P2o
        SubCCSView1DArray Z_P3o
        SubCCSView1DArray Z_P4o

cdef class BeamsplitterValues(BaseCValues):
    cdef public:
        double R
        double T
        double L
        double phi
        double Rcx
        double Rcy
        double xbeta
        double ybeta
        double mass
        double signal_gain
        double alpha

cdef class BeamsplitterWorkspace(ConnectorWorkspace):
    cdef public:
        np.ndarray Is
        KnmMatrix K12
        KnmMatrix K21
        KnmMatrix K13
        KnmMatrix K31
        KnmMatrix K24
        KnmMatrix K42
        KnmMatrix K34
        KnmMatrix K43

        np.ndarray K12_loss
        np.ndarray K21_loss
        np.ndarray K13_loss
        np.ndarray K31_loss
        np.ndarray K24_loss
        np.ndarray K42_loss
        np.ndarray K34_loss
        np.ndarray K43_loss

        double cos_alpha
        double cos_alpha_2
        double nr1
        double nr2

        dict knm_matrices
        dict knm_losses
        dict _prev_bh
        Py_ssize_t car_p1o_rhs_idx, car_p1i_rhs_idx
        Py_ssize_t car_p2o_rhs_idx, car_p2i_rhs_idx
        Py_ssize_t car_p3o_rhs_idx, car_p3i_rhs_idx
        Py_ssize_t car_p4o_rhs_idx, car_p4i_rhs_idx
        Py_ssize_t car_p_num_hom
    cdef:
        BeamsplitterValues bv
        BeamsplitterConnections bc


cdef class ModulatorWorkspace(ConnectorWorkspace):
    cdef public:
        np.ndarray Is
        KnmMatrix K12
        KnmMatrix K21
        np.ndarray K12_loss
        np.ndarray K21_loss

        dict knm_matrices
        dict knm_losses
        dict coupling_orders
