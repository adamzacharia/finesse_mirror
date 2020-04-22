from finesse.solutions.base import BaseSolution
from finesse.solutions.base cimport BaseSolution

import numpy as np
cimport numpy as np


cdef class ArraySolution(BaseSolution):
    cdef:
        readonly np.ndarray _outputs
        readonly np.dtype _dtype
        readonly int _axes
        readonly int _num
        public list _units
        readonly object _model
        readonly tuple x
        readonly tuple params

    cpdef update(self, object index, bint mask=?)
