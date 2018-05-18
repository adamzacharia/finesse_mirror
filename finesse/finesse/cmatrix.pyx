"""
Testing CMatrix documentation.

.. note::
    Only classes/methods with declared with ``cpdef`` or ``def`` will
    be documented - any class declared as ``cdef`` will not generate
    documentation (even if it contains ``cpdef`` or ``def`` methods)!
"""

import numpy as np
cimport numpy as np
import cython
from cython cimport view

from cython.operator cimport dereference as deref
from libc.stdio cimport printf
from libc.stdint cimport int64_t

import array                # Python builtin module
from cpython cimport array  # array.pxd / arrayarray.h

#--------------------------------------------------------------------------------------------------------
#--------------------------------------------------------------------------------------------------------
# Declarations
#--------------------------------------------------------------------------------------------------------
#--------------------------------------------------------------------------------------------------------

COMPLEX = np.complex128
ctypedef np.complex128_t complex_t
ctypedef np.npy_intp SIZE_t

cdef extern from "stdlib.h":
    void  free(void* ptr)
    void* malloc(size_t size)
    void* calloc(size_t nitems, size_t size)
    void* realloc(void* ptr, size_t size)

cdef extern from "klu.h":
    cdef int KLU_OK = 0

    ctypedef struct klu_l_symbolic:
        pass

    ctypedef struct klu_l_numeric:
        pass

    ctypedef struct klu_l_common:
        int ordering
        int scale
        int btf
        int maxwork
        int status

    cdef int klu_l_defaults(klu_l_common* Common)
    cdef klu_l_symbolic *klu_l_analyze(int64_t num_eqs,
                                       int64_t *col_ptr,
                                       int64_t *row_idx,
                                       klu_l_common* Common)

    cdef klu_l_numeric *klu_zl_factor(int64_t *col_ptr,
                                      int64_t *row_idx,
                                      double *values,
                                      klu_l_symbolic *Symbolic,
                                      klu_l_common *Common)


    cdef void        klu_zl_refactor(int64_t *col_ptr,
                                     int64_t *row_idx,
                                     double *values,
                                     klu_l_symbolic *Symbolic,
                                     klu_l_numeric *Numeric,
                                     klu_l_common *Common)


    cdef int klu_zl_sort(klu_l_symbolic *Symbolic, klu_l_numeric *Numeric, klu_l_common* Common);

    cdef int klu_zl_free_numeric(klu_l_numeric **Numeric, klu_l_common *Common)
    cdef int klu_l_free_symbolic(klu_l_symbolic **Symbolic, klu_l_common *Common)

    cdef long klu_zl_solve (klu_l_symbolic *, klu_l_numeric *, int64_t, int64_t, double *, klu_l_common *) ;
    cdef long klu_zl_tsolve(klu_l_symbolic *, klu_l_numeric *, int64_t, int64_t, double *, int64_t, klu_l_common * ) ;
#--------------------------------------------------------------------------------------------------------
#--------------------------------------------------------------------------------------------------------
# Definitions
#--------------------------------------------------------------------------------------------------------
#--------------------------------------------------------------------------------------------------------

cdef sortkey(x):
    return int(x[1])

cdef class CCSMatrix:
    cdef:
        unicode __name
        dict __indexes

        int64_t num_eqs
        int allocated
        int num_nodes

        int64_t   __sub_matrix_size
        int64_t   *row_idx
        int64_t   *col_ptr
        complex_t *values
        complex_t *rhs
        np.ndarray rhs_view

        int64_t   __nnz
        int[:, :] viewa
        dict sub_columns
        dict sub_column_starts
        list __callbacks
        object __weakref__


    def __init__(self, name):
        self.__name = name
        self.__indexes = {}
        self.sub_columns = {}
        self.num_nodes   = 0
        self.num_eqs     = 0
        self.allocated   = 0

        self.values  = NULL
        self.col_ptr = NULL
        self.row_idx = NULL
        self.__nnz  = 0
        self.__sub_matrix_size = -1
        self.__callbacks = []

    @property
    def indexes(self): return self.__indexes

    @property
    def sub_matrix_size(self): return self.__sub_matrix_size

    @property
    def name(self): return self.__name

    def __dealloc__(self):
        if self.col_ptr: free(self.col_ptr)
        if self.row_idx: free(self.row_idx)
        if self.values:  free(self.values)
        if self.rhs:     free(self.rhs)

    cpdef add_diagonal_submatrix(self, int64_t _from, int64_t _to, unicode name):
        if _from not in self.sub_columns:
            self.sub_columns[_from] = list()

        self.sub_columns[_from].append(('d', _to, name))

    cpdef add_submatrix(self, int64_t _from, int64_t _to, unicode name, callback):
        if _from not in self.sub_columns:
            self.sub_columns[_from] = list()

        self.sub_columns[_from].append(('m', _to, name))
        self.__callbacks.append(callback)

    cpdef set_rhs(self, index, value):
        self.rhs_view[index] = value

    cpdef construct(self, int submatrix_size):
        if submatrix_size < 1:
            raise Exception ("Sub-matrix size must be >= 1")

        self.__sub_matrix_size = submatrix_size

        cdef int64_t i      = 0
        cdef int64_t j      = 0
        cdef int64_t cnnz   = 0
        cdef int64_t crow   = 0
        cdef int64_t ccol   = 0
        cdef int64_t nsc    = len(self.sub_columns.keys()) # number of sub_columns
        cdef int64_t nnz    = 0

        for i in range(nsc):
            # sort so that the the submatrices are in row order
            self.sub_columns[i].sort(key=sortkey)

            for sm in self.sub_columns[i]:
                # count how many elements per column...
                if sm[0] == 'm': # matrix
                    nnz += submatrix_size * submatrix_size
                elif sm[0] == 'd': # diagonal
                    nnz += submatrix_size
                elif sm[0] == 'e': # equation?
                    nnz += 0

        # needs to include number of other equations too here later
        self.num_eqs = nsc * submatrix_size

        self.col_ptr = <int64_t*>   malloc(sizeof(int64_t)   * (self.num_eqs + 1))
        self.row_idx = <int64_t*>   malloc(sizeof(int64_t)   * nnz)
        self.values  = <complex_t*> malloc(sizeof(complex_t) * nnz)
        self.rhs     = <complex_t*> malloc(sizeof(complex_t) * self.num_eqs)

        self.rhs_view = np.asarray(<complex_t[:self.num_eqs]>self.rhs)

        cnnz = 0 # current element number
        ccol = 0 # current column in a submatrix
        crow = 0 # current row

        self.sub_column_starts = {}

        for i in range(nsc): # For each subcolumn...
            self.sub_column_starts[i] = <int64_t> cnnz

            for j in range(submatrix_size): # then for each actual column in the submatrices
                ccol = i*submatrix_size + j
                self.col_ptr[ccol] = cnnz # set the starting location of the column in the pointer vector

                for sm in self.sub_columns[i]: # select each submatrix...
                    crow = sm[1] * submatrix_size # get actual starting row index of a submatrix

                    # then set the elements in the column for...
                    if sm[0] == 'm': # a matrix
                        for k in range(submatrix_size):
                            self.row_idx[cnnz+k] = crow + k
                            self.values[cnnz+k] = complex(ccol, crow+k)

                        cnnz += submatrix_size

                    elif sm[0] == 'd': # a diagonal
                        self.row_idx[cnnz] = crow + j # set the diagonal position
                        # set all diagonals to be -I, saves setting the main diagonal later anyway
                        # any component diagonals will be overwritten by the components
                        self.values[cnnz] = complex(-1,0)
                        cnnz += 1
                    elif sm[0] == 'e': # a equation?
                        cnnz += 0

        self.col_ptr[self.num_eqs] = cnnz
        self.__nnz = cnnz

        for cb in self.__callbacks:
            cb._updateview_()


    cpdef get_matrix(self, int64_t _from, int64_t _to):
        cdef:
            int64_t cdx = 0 # index where subcolumn starts in values array
            int64_t rowcount = 0

            str _type = ""
            int64_t sdx = 0 # actual row index where submatrix starts

            complex_t[:] ptr

        cdx = self.sub_column_starts[_from] # actual index in sparse format where this subcolumn starts

        for _ in self.sub_columns[_from] :
            if _[1] == _to:
                _type = _[0]
                sdx = rowcount

            if _[0] == "d":
                rowcount += 1
            elif _[0] == "m":
                rowcount += self.sub_matrix_size
            else:
                raise Exception("Unexpected result {}".format(_[0]))

        # get a memoryview of the entire subcolumn
        ptr = <complex_t[:(rowcount*self.sub_matrix_size)]>(self.values + cdx)
        # numpy array view of the matrix which we reshape into the proper
        # subcolumn size
        arr = np.asarray(ptr).reshape(self.sub_matrix_size, rowcount).T

        # now we return a numpy view of just the part of the matrix requested
        if _type == "d":
            return arr[sdx, :]
        elif _type == "m":
            return arr[sdx:(sdx+self.sub_matrix_size), :]
        else:
            raise Exception("Submatrix connecting {} -> {} does not exist".format(_from, _to))


    @property
    def num_equations(self):
        return self.num_eqs

    def print_matrix(self):
        #for n in self.sub_columns:
        #   print(self.sub_columns[n])

        print("")
        print("Matrix {}: nnz={} neqs={}".format(self.name, self.__nnz, self.num_eqs))
        print("    (col, row) = value")
        ccol = -1
        for i in range(self.__nnz):
            if self.col_ptr[ccol+1] == i:
                ccol += 1

            print("    ({}, {}) = {}".format(ccol, self.row_idx[i], self.values[i]))

    def print_rhs(self):
        print("")
        print("Vector {}: neqs={}".format(self.name, self.__nnz, self.num_eqs))
        print("    (row) = value")

        for i in range(self.num_eqs):
            print("    ({}) = {}".format(i, self.rhs_view[i]))


    def clear_rhs(self):
        self.rhs_view[:] = 0


cdef class SubMatrixView:
    """
    This class represents a sub-matrix view of a sparse matrix. This allows
    code to access and set values without worrying about the underlying
    sparse compression being used. Although so far this is just for CCS
    formats.

    This object will get a view of a n-by-m sub-matrix starting at index (i,j).
    The values of his matrix will be set initially to the coordinates.
    """
    cdef CCSMatrix M
    cdef Py_ssize_t _from, _to
    cdef np.ndarray A

    def __init__(self, CCSMatrix Matrix, Py_ssize_t _from, Py_ssize_t _to, unicode name):
        self.M      = Matrix
        self._from  = _from
        self._to    = _to

        self.M.add_submatrix(_from, _to, name, self)

    cpdef _updateview_(self):
        self.A = self.M.get_matrix(self._from, self._to)

    def __getitem__(self, key):
        return self.A[key]

    def __setitem__(self, slice key, np.ndarray[np.complex128_t, ndim=2, mode="c"] value):
        if key == slice(None,None,None):
            # replace all elements
            self.A[:] = value
        else:
            print(key, value)
            raise NotImplemented()






cdef class MatrixViewDiagonal:
    """
    This class represents a diagonal only sub-matrix view of a sparse matrix. This allows
    code to access and set values without worrying about the underlying
    sparse compression being used. Although so far this is just for CCS
    formats.

    This object will get a view of a n-by-n sub-matrix starting at index (i,j).
    The values of his matrix will be set initially to the coordinates.
    """
    cdef CCSMatrix M
    cdef Py_ssize_t from_node, to_node

    def __init__(self, CCSMatrix Matrix,  Py_ssize_t from_node, Py_ssize_t to_node, unicode name):
        self.M         = Matrix
        self.from_node = from_node
        self.to_node   = to_node

        self.M.add_diagonal_submatrix(from_node, to_node, name)

    def __setitem__(self, key, value):
        raise NotImplemented()






cdef class KLUMatrix(CCSMatrix):
    cdef klu_l_common Common
    cdef klu_l_numeric* Numeric
    cdef klu_l_symbolic* Symbolic

    def __cinit__(self, unicode name, int klu_ordering=0, int klu_scale=2, int klu_btf=1, int klu_maxwork=0):
        self.Symbolic = NULL;
        self.Numeric  = NULL;

        klu_l_defaults(&self.Common);

        self.Common.ordering = klu_ordering;
        self.Common.scale    = klu_scale;
        self.Common.btf      = klu_btf;
        self.Common.maxwork  = klu_maxwork;

    def __dealloc__(self):
        if self.Numeric:  klu_zl_free_numeric(&self.Numeric, &self.Common)
        if self.Symbolic: klu_l_free_symbolic(&self.Symbolic, &self.Common)

    def factor(self):
        self.Symbolic = klu_l_analyze(self.num_eqs,
                                      self.col_ptr,
                                      self.row_idx,
                                      &self.Common)

        if self.Common.status != KLU_OK:
            raise Exception("An error occurred in KLU during analysis: STATUS={}".format(self.Common.status))

        self.Numeric = klu_zl_factor(self.col_ptr,
                                     self.row_idx,
                                     <double*>self.values,
                                     self.Symbolic,
                                     &(self.Common))

        if self.Common.status != KLU_OK:
            raise Exception("An error occurred in KLU during analysis: STATUS={}".format(self.Common.status))

        klu_zl_sort(self.Symbolic, self.Numeric, &(self.Common))

        if self.Common.status != KLU_OK:
            raise Exception("Sort failed. STATUS={}".format(self.Common.status))

    def refactor(self):
        klu_zl_refactor(self.col_ptr,
                        self.row_idx,
                         <double*>self.values,
                         self.Symbolic,
                         self.Numeric,
                         &(self.Common))

        if self.Common.status != KLU_OK:
            raise Exception("An error occurred in KLU during refactor: STATUS={}".format(self.Common.status))



    cpdef solve(self, int transpose=False, conjugate=False):
        if transpose:
            klu_zl_tsolve(self.Symbolic, self.Numeric, self.num_eqs, 1, <double*>self.rhs, conjugate, &self.Common);
        else:
            klu_zl_solve( self.Symbolic, self.Numeric, self.num_eqs, 1, <double*>self.rhs, &self.Common);

        rtn = self.rhs_view.copy()
        rtn.flags.writeable = False

        return rtn

