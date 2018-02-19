from cython.operator cimport dereference as deref
from libc.stdio cimport printf
from libc.stdint cimport int64_t

import numpy as np
cimport numpy as np
import cython

#--------------------------------------------------------------------------------------------------------
#--------------------------------------------------------------------------------------------------------
# Declarations
#--------------------------------------------------------------------------------------------------------
#--------------------------------------------------------------------------------------------------------

DTYPE = np.complex128
ctypedef np.complex128_t DTYPE_t
	
cdef extern from "stdlib.h":
	void free(void* ptr)
	void* malloc(size_t size)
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
									  klu_l_common* Common)
									  
	cdef int klu_zl_sort(klu_l_symbolic *Symbolic, klu_l_numeric *Numeric, klu_l_common* Common);			  
	
	cdef int klu_zl_free_numeric(klu_l_numeric **Numeric, klu_l_common *Common)
	cdef int klu_l_free_symbolic(klu_l_symbolic **Symbolic, klu_l_common *Common)
	
	
cdef extern from "GraphBLAS.h":
	ctypedef struct GrB_Matrix:
		int64_t nrows				# number of rows
		int64_t ncols				# number of columns
		int64_t nzmax				# size of i and x arrays
		int64_t *p   				# column pointers, array of size ncols+1
		int64_t *i   				# row indices, array of size nzmax
		void *x  					# values, size nzmax each size A->type->size
		
	ctypedef enum GrB_Mode:
		GrB_NONBLOCKING,    # methods may return with pending computations
		GrB_BLOCKING        # no computations are ever left pending
		
	ctypedef enum GrB_Info:
		GrB_SUCCESS,                # all is well
		GrB_NO_VALUE,               # A(i,j) requested but not there
		GrB_UNINITIALIZED_OBJECT,   # object has not been initialized
		GrB_INVALID_OBJECT,         # object is corrupted
		GrB_NULL_POINTER,           # input pointer is NULL
		GrB_INVALID_VALUE,          # generic error code; some value is bad
		GrB_INVALID_INDEX,          # a row or column index is out of bounds;
		                            # used for indices passed as scalars, not
		                            # in a list.
		GrB_DOMAIN_MISMATCH,        # object domains are not compatible
		GrB_DIMENSION_MISMATCH,     # matrix dimensions do not match
		GrB_OUTPUT_NOT_EMPTY,       # output matrix already has values in it
		GrB_OUT_OF_MEMORY,          # out of memory
		GrB_INSUFFICIENT_SPACE,     # output array not large enough
		GrB_INDEX_OUT_OF_BOUNDS,    # a row or column index is out of bounds;
		                            # used for indices in a list of indices.
		GrB_PANIC                   # SuiteSparse:GraphBLAS never panics
		
	ctypedef long GrB_Index
	ctypedef int GrB_Type
			
	cdef GrB_Info GrB_Matrix_setElement(GrB_Matrix A, void* value, GrB_Index i, GrB_Index j)
	cdef GrB_Info GrB_init(GrB_Mode mode)
	cdef GrB_Info GrB_free(GrB_Matrix *M)
	cdef GrB_Info GrB_Matrix_new(GrB_Matrix *A, const GrB_Type type, const GrB_Index nrows, const GrB_Index ncols) 
	cdef GrB_Info GrB_Matrix_nvals(GrB_Index *x, GrB_Matrix A)
	cdef GrB_Info GrB_Matrix_ncols(GrB_Index *x, GrB_Matrix A)
	cdef GrB_Info GrB_Matrix_nrows(GrB_Index *x, GrB_Matrix A)
	cdef GrB_Info GrB_Matrix_extractTuples_UDT (GrB_Index *I,               # array for returning row indices of tuples
											    GrB_Index *J,               # array for returning col indices of tuples
											    void *X,                    # array for returning values of tuples
											    GrB_Index *nvals,           # I,J,X size on input; # tuples on output
											    const GrB_Matrix A          # matrix to extract tuples from
												)
	
cdef extern from "usercomplex.h":
	cdef GrB_Info Complex_init ()
	cdef GrB_Type Complex

#--------------------------------------------------------------------------------------------------------
#--------------------------------------------------------------------------------------------------------
# Definitions
#--------------------------------------------------------------------------------------------------------
#--------------------------------------------------------------------------------------------------------

cdef class CCSMatrix:
	cdef GrB_Matrix A
	cdef unicode __name
	cdef dict __indexes
	
	cdef long num_eqs
	
	def __cinit__(self, *args, **kwargs):
		GrB_init (GrB_NONBLOCKING)
		
		if not Complex:
			Complex_init()
		
		self.num_eqs = 0
		
	def __init__(self, name):
		self.__name = name
		self.__indexes = {}
		
	@property
	def indexes(self): return self.__indexes
		
	@property
	def name(self): return self.__name
		
	def start(self, long num_equations):
		if num_equations <= 0:
			raise Exception("Number of matrix equations must be > 0")
			
		self.num_eqs = num_equations;
		GrB_Matrix_new(&self.A, Complex, num_equations, num_equations);
	
	def __dealloc__(self):
		GrB_free(&self.A)
	
	def __setitem__(self, tuple key, complex value):
		GrB_Matrix_setElement(self.A, <void*>&value, key[0], key[1]);
	
	@cython.boundscheck(False)
	@cython.wraparound(False)
	cpdef setDiagonal(self):
		cdef GrB_Index nrows;
		GrB_Matrix_nrows (&nrows, self.A) ;
		cdef double complex c = complex(-1,0)
		
		for k in range(nrows):
			GrB_Matrix_setElement(self.A, <void*>&c, k, k);
			
	@cython.boundscheck(False)
	@cython.wraparound(False)
	cpdef setMatrix(self, GrB_Index i, GrB_Index j, np.ndarray[np.complex128_t, ndim=2, mode="c"] M):
		
		cdef np.complex128_t [:, :] view = M
		cdef GrB_Index col, row
		
		for col in range(M.shape[1]):
			for row in range(M.shape[0]):
				GrB_Matrix_setElement(self.A, <void*>&M[row, col], i+row, j+col);

	@property
	def numEquations(self):
		return bool(self.num_eqs)
	
	def printMatrix(self):
		cdef GrB_Index nrows, ncols, nentries ;

		GrB_Matrix_nvals (&nentries, self.A) ;
		GrB_Matrix_nrows (&nrows, self.A) ;
		GrB_Matrix_ncols (&ncols, self.A) ;

		printf("\n%% GraphBLAS matrix: nrows: %.16g ncols %.16g entries: %.16g\n", <double>nrows, <double>ncols, <double>nentries) ;

		cdef GrB_Index *I = <GrB_Index*>malloc (nentries * sizeof (GrB_Index)) ;
		cdef GrB_Index *J = <GrB_Index*>malloc (nentries * sizeof (GrB_Index)) ;
		cdef double complex *X = <double complex*>malloc (nentries * sizeof (double complex)) ;

		GrB_Matrix_extractTuples_UDT (I, J, X, &nentries, self.A) ;

		printf ("sparse (%.16g,%.16g) ;\n", <double> nrows, <double> ncols) ;
		
		for k in range(nentries):
			print("    ({},{}) =  ({}) + ({})*1i ".format(I[k], J[k], np.real(X[k]), np.imag(X[k])))

		free (I);
		free (J);
		free (X);

cdef class MatrixView:
	"""
	This class represents a sub-matrix view of a sparse matrix. This allows
	code to access and set values without worrying about the underlying
	sparse compression being used. Although so far this is just for CCS
	formats. 
	
	This object will get a view of a n-by-m sub-matrix starting at index (i,j).
	The values of his matrix will be set initially to the coordinates.
	"""
	cdef CCSMatrix M
	cdef Py_ssize_t i, j, n, m
	
	def __init__(self, CCSMatrix Matrix, Py_ssize_t i, Py_ssize_t j, Py_ssize_t n, Py_ssize_t m):
		"""
		Tests
		"""
		self.M = Matrix
		self.i = i
		self.j = j
		self.n = n
		self.m = m
		
		for _n in range(n):
			for _m in range(m):
				self.M[i+_n,j+_m] = i+_n+(j+_m)*1j
		
			
	def __setitem__(self, key, np.ndarray[np.complex128_t, ndim=2, mode="c"] value):	
		cdef int sx, sy
		
		sx = value.shape[0]
		sy = value.shape[1]
	
		if sx != self.n:
			raise Exception("Size incorrect: rows provided {}, expected {}".format(sx, self.n))
			
		if sy != self.m:
			raise Exception("Size incorrect: cols provided {}, expected {}".format(sy, self.m))
	
		if key == slice(None,None,None):
			# replace all elements
			self.M.setMatrix(self.i, self.j, value)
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
	cdef Py_ssize_t i,j,n

	def __init__(self, CCSMatrix Matrix, Py_ssize_t i, Py_ssize_t j, Py_ssize_t n):
		self.M = Matrix
		self.i = i
		self.j = j
		self.n = n

		for _n in range(n):
			self.M[i+_n, j+_n] = (i + _n) + (j + _n)*1j
			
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
		pass
		# There's no efficient way of getting access to the underlying CCS matrix in the GraphBLAS object
		# for solving a matrix, so leaving this here for now...
#		self.Symbolic = klu_l_analyze(self.num_eqs,
#									  self.A.p,
#									  self.A.i,
#									  &self.Common)
#
#		if self.Common.status != KLU_OK:
#			raise Exception("An error occurred in KLU during analysis: STATUS={}".format(self.Common.status))
#
#		self.Numeric = klu_zl_factor(self.col_ptr,
#									 self.row_idx,
#									 self.values,
#									 self.Symbolic,
#									 &(self.Common))
#										
#		if self.Common.status != KLU_OK:
#			raise Exception("An error occurred in KLU during analysis: STATUS={}".format(self.Common.status))
#		else:
#			klu_zl_sort(self.Symbolic, self.Numeric, &(self.Common))

		
	