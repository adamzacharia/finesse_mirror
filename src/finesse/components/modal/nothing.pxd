from cpython.ref cimport PyObject

from finesse.cmatrix cimport SubCCSView2DArray
from finesse.components.workspace cimport ConnectorWorkspace


cdef struct nothing_noise_sources:
    PyObject*** P1i
    PyObject*** P2i


cdef class NothingNoiseSources:
    cdef readonly:
        SubCCSView2DArray P1i
        SubCCSView2DArray P2i
    cdef:
        nothing_noise_sources ptrs

cdef class NothingWorkspace(ConnectorWorkspace):
    cdef:
        NothingNoiseSources ns
        bint p1_connected
        bint p2_connected
