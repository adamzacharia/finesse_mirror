from finesse.element cimport ElementWorkspace
from finesse.simulations.basematrix cimport CarrierSignalMatrixSimulation

ctypedef object (*fptr_c_fill)(ConnectorWorkspace)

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

cdef class ConnectorMatrixSimulationInfo:
    cdef:
        readonly object connections
        FillFuncWrapper fn_c  # C fill function
        object fn_py  # Python fill function
        FillFuncWrapper fn_rhs_c  # C RHS fill function
        object fn_rhs_py  # Python RHS fill function
        readonly ConnectorCallbacks callback_flag # flag stating which fill methods are to be called
        readonly bint refill # Should this matrix be refilled continuously
        readonly dict connection_settings

cdef class ConnectorWorkspace(ElementWorkspace):
    cdef:
        ConnectorMatrixSimulationInfo carrier
        ConnectorMatrixSimulationInfo signal

        readonly CarrierSignalMatrixSimulation sim

    cpdef compile_abcd_cy_exprs(self)
