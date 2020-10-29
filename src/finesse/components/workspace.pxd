from finesse.simulations.base cimport BaseSimulation
from finesse.element cimport ElementWorkspace

ctypedef object (*fptr_c_fill)(ConnectorWorkspace)

cpdef enum ConnectorCallbacks:
    FILL_MATRIX = 1,
    FILL_RHS = 2,
    FILL_QNOISE_RHS = 4


cpdef enum ConnectionSetting:
    DISABLED = 0,
    DIAGONAL = 1,
    MATRIX = 2


cdef class FillFuncWrapper:
    cdef fptr_c_fill func
    @staticmethod
    cdef FillFuncWrapper make_from_ptr(fptr_c_fill f)


cdef class ConnectorWorkspace(ElementWorkspace):
    cdef:
        readonly object connections
        FillFuncWrapper fn_c  # C fill function
        object fn_py  # Python fill function
        FillFuncWrapper fn_rhs_c  # C fill function
        object fn_rhs_py  # Python fill function
        FillFuncWrapper fn_qnoise_rhs_c  # C fill function
        object fn_qnoise_rhs_py  # Python fill function
        readonly bint refill # Should this matrix be refilled continuously
        readonly BaseSimulation sim
        readonly ConnectorCallbacks callback_flag
        readonly dict connection_settings

    cpdef compile_abcd_cy_exprs(self)
