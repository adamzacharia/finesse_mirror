from finesse.element cimport ElementWorkspace
from finesse.simulations.basematrix cimport CarrierSignalMatrixSimulation

ctypedef object (*fptr_c_fill)(ConnectorWorkspace)
ctypedef int (*fptr_c_gouy)(ConnectorWorkspace) except -1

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

cdef class GouyFuncWrapper:
    cdef fptr_c_gouy func
    @staticmethod
    cdef GouyFuncWrapper make_from_ptr(fptr_c_gouy f)

cdef class ConnectorMatrixSimulationInfo:
    cdef:
        readonly object connections
        readonly object noise_sources
        FillFuncWrapper fn_c  # C fill function
        object fn_py  # Python fill function
        FillFuncWrapper fn_rhs_c  # C RHS fill function
        object fn_rhs_py  # Python RHS fill function
        FillFuncWrapper fn_quantum_noise_c  # C noise input fill function
        object fn_quantum_noise_py  # Python noise input fill function
        readonly ConnectorCallbacks callback_flag # flag stating which fill methods are to be called
        readonly bint refill # Should this matrix be refilled continuously
        readonly dict connection_settings

cdef class ConnectorWorkspace(ElementWorkspace):
    cdef readonly:
        ConnectorMatrixSimulationInfo carrier
        ConnectorMatrixSimulationInfo signal
        CarrierSignalMatrixSimulation sim
    cdef:
        readonly GouyFuncWrapper fn_gouy_c  # C set Gouy phase function
        readonly object fn_gouy_py  # Python set gouy function

    cpdef compile_abcd_cy_exprs(self)
