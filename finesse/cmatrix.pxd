cimport numpy as np
from cpython.ref cimport PyObject
from finesse.cmath cimport complex_t

cdef class SubCCSView:
    cdef:
        object M
        Py_ssize_t _from, _to
        readonly bint conjugate_fill # Maybe this can be public and changeable for some reason...

    cpdef np.ndarray A

    cdef void fill_za(self, complex_t a)
    cdef void fill_zd(self, np.ndarray[np.complex128_t, ndim=1, mode="c"] D)
    cdef void fill_za_zm(self, complex_t a, np.ndarray[np.complex128_t, ndim=2, mode="c"] M)
    cdef void fill_zm(self, np.ndarray[np.complex128_t, ndim=2, mode="c"] M)

cdef class SubCCSView1DArray:
    cdef PyObject** views
    cdef readonly Py_ssize_t size
