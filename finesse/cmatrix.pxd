cimport numpy as np
from cpython.ref cimport PyObject
from finesse.cmath cimport complex_t

cdef extern from "klu.h":
    ctypedef long SuiteSparse_long

cdef class SubCCSView:
    cdef:
        object M
        Py_ssize_t _from, _to
        readonly bint conjugate_fill
        readonly int stride1 # in units of 16 bytes
        readonly int stride2 # in units of 16 bytes
        readonly int size1
        readonly int size2
        readonly SuiteSparse_long start_idx
        complex_t* ptr
        np.ndarray A

    cdef void fill_za(self, complex_t a)
    cdef void fill_zd(self, complex_t[::1] D)
    cdef void fill_zd_2(self, complex_t* D, int s1) nogil
    cdef void fill_za_zm(self, complex_t a, complex_t[:,::1] M)
    cdef void fill_za_zm_2(self, complex_t a, complex_t* M, int s1, int s2)
    cdef void fill_zm(self, complex_t[:, ::1] M)

cdef class SubCCSView1DArray:
    cdef PyObject** views
    cdef readonly Py_ssize_t size
