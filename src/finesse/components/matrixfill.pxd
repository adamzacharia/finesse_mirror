from finesse.cmatrix cimport SubCCSView, SubCCSView1DArray
from finesse.knm cimport KnmMatrix
from finesse.cymath cimport complex_t
#from finesse.simulations.base cimport frequency_info_t, ModelData
from finesse.simulations.base cimport BaseSimulation

from cpython.ref cimport PyObject

import numpy as np
cimport numpy as np

ctypedef object (*fptr_c_fill)(ConnectorWorkspace)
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

    cpdef get_output(self)

cdef class MaskedDetectorWorkspace(DetectorWorkspace):
    cdef:
        Py_ssize_t* mode_indices
        readonly Py_ssize_t num_HOMs
        readonly bint has_mask

    cpdef void setup_mask(self, BaseSimulation sim)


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
