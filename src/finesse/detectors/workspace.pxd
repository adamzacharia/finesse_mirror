from finesse.simulations.base cimport BaseSimulation
from finesse.element cimport ElementWorkspace

import numpy as np
cimport numpy as np

ctypedef object (*fptr_c_output)(DetectorWorkspace)

cdef class OutputFuncWrapper:
    cdef fptr_c_output func
    @staticmethod
    cdef OutputFuncWrapper make_from_ptr(fptr_c_output f)


cdef class DetectorWorkspace(ElementWorkspace):
    cdef:
        OutputFuncWrapper fn_c  # C output function
        object fn_py  # Python output function
        readonly BaseSimulation[:] sims
        np.flatiter flatiter

        Py_ssize_t block_size # Size of output (typically unity)

    cpdef get_output(self)


cdef class MaskedDetectorWorkspace(DetectorWorkspace):
    cdef:
        Py_ssize_t* mode_indices
        readonly Py_ssize_t num_HOMs
        readonly bint has_mask

    cpdef setup_mask(self, BaseSimulation sim)
    cdef bint hom_in_modes(self, Py_ssize_t hom_idx)
