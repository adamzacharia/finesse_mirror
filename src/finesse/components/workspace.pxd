from finesse.simulations.base cimport BaseSimulation
from finesse.element cimport ElementWorkspace

ctypedef object (*fptr_c_fill)(ConnectorWorkspace)

cpdef enum ConnectorCallbacks:
    FILL_MATRIX = 1,
    FILL_RHS = 2,
    FILL_NOISE = 4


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
        readonly object noise_sources
        FillFuncWrapper fn_c  # C fill function
        object fn_py  # Python fill function
        FillFuncWrapper fn_rhs_c  # C RHS fill function
        object fn_rhs_py  # Python RHS fill function
        FillFuncWrapper fn_noise_c  # C noise input fill function
        object fn_noise_py  # Python noise input fill function
        readonly bint refill # Should this matrix be refilled continuously
        readonly BaseSimulation sim
        readonly ConnectorCallbacks callback_flag # flag stating which fill methods are to be called
        readonly dict connection_settings

    cpdef compile_abcd_cy_exprs(self)
