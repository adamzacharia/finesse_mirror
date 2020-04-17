cimport numpy as np
from finesse.cmath cimport complex_t # type: np.complex128_t (i.e. double complex)

cdef class KnmMatrix:
    cdef:
        readonly np.ndarray data
        complex_t[:, ::1] data_view
        complex_t* ptr
        int stride1
        int stride2
        readonly np.ndarray modes
        int[:, ::1] modes_view

        object model
        object comp
        unicode kdir
