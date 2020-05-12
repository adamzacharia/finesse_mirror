from finesse.simulations.base cimport BaseSimulation
from finesse.cmatrix cimport CCSMatrix

cdef class BaseMatrixSimulation(BaseSimulation):
    cdef:
        CCSMatrix _M
