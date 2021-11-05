from finesse.solutions.base import BaseSolution
from finesse.solutions.base cimport BaseSolution

from cpython.ref cimport PyObject

import numpy as np
cimport numpy as np


cdef class ArraySolution(BaseSolution):
    cdef:
        readonly np.ndarray _outputs
        readonly np.dtype dtype
        readonly int _axes
        readonly int _num
        readonly tuple shape
        public list _units
        readonly tuple x
        readonly tuple params
        readonly tuple detectors
        readonly bint masked
        readonly object _initial_trace
        PyObject** workspaces
        Py_ssize_t num_workspaces

    cdef void _set_initial_trace_solution(self, trace_sol)

    cpdef int update(self, int index, bint mask)
    cpdef enable_update(self, detector_workspaces)
