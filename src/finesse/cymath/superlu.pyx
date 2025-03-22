from .cmatrix cimport CCSMatrix
from libc.stdlib cimport calloc, free
cimport cython
from finesse.cymath cimport complex_t

cdef extern from "slu_dcomplex.h":
    ctypedef struct doublecomplex:
        double r
        double i

cdef extern from "slu_zdefs.h":
    ctypedef enum fact_t:
        DOFACT, SamePattern, SamePattern_SameRowPerm, FACTORED

    ctypedef enum trans_t:
        NOTRANS, TRANS, CONJ

    ctypedef struct superlu_options_t:
        fact_t Fact

    ctypedef struct SuperMatrix:
        pass

    ctypedef struct SuperLUStat_t:
        pass

    ctypedef struct GlobalLU_t:
        pass

    ctypedef enum Stype_t:
        SLU_NC,
        SLU_NCP,
        SLU_NR,
        SLU_SC,
        SLU_SCP,
        SLU_SR,
        SLU_DN,
        SLU_NR_loc

    ctypedef enum Dtype_t:
        SLU_S,
        SLU_D,
        SLU_C,
        SLU_Z

    ctypedef enum Mtype_t:
        SLU_GE,
        SLU_TRLU,
        SLU_TRUU,
        SLU_TRL,
        SLU_TRU,
        SLU_SYL,
        SLU_SYU,
        SLU_HEL,
        SLU_HEU

    ctypedef struct GlobalLU_t:
        pass

    void zgssv(
        superlu_options_t *options,
        SuperMatrix *A,
        int *perm_c,
        int *perm_r,
        SuperMatrix *L,
        SuperMatrix *U,
        SuperMatrix *B,
        SuperLUStat_t *stat,
        int *info
    )
    void zgstrs(
        trans_t trans,
        SuperMatrix *L,
        SuperMatrix *U,
        int *perm_c,
        int *perm_r,
        SuperMatrix *B,
        SuperLUStat_t *stat,
        int *info
    )

    void zgstrf(
        superlu_options_t *options,
        SuperMatrix *A,
        int relax,
        int panel_size,
        int *etree,
        void *work,
        int lwork,
        int *perm_c,
        int *perm_r,
        SuperMatrix *L,
        SuperMatrix *U,
        GlobalLU_t *Glu,
        SuperLUStat_t *stat,
        int *info
    )

    void zCreate_CompCol_Matrix(
        SuperMatrix *A,
        int m,
        int n,
        int nnz,
        doublecomplex *nzval,
        int *rowind,
        int *colptr,
        Stype_t stype,
        Dtype_t dtype,
        Mtype_t mtype
    )

    void zCreate_Dense_Matrix(
        SuperMatrix *X,
        int m,
        int n,
        doublecomplex *x,
        int ldx,
        Stype_t stype,
        Dtype_t dtype,
        Mtype_t mtype
    )

cdef extern from "slu_util.h":
    void Destroy_CompCol_Matrix(SuperMatrix *A)
    void Destroy_SuperMatrix_Store(SuperMatrix *A)
    void Destroy_SuperNode_Matrix(SuperMatrix *A)
    void Destroy_Dense_Matrix(SuperMatrix *A)
    void set_default_options(superlu_options_t *options)
    void StatFree(SuperLUStat_t *stat)

cdef class SuperLUMatrix(CCSMatrix):
    """SuperLU CCS matrix

    Parameters
    ----------
    name : unicode
        The name of the matrix.
    """
    cdef:
        SuperMatrix A, L, U, B
        int *perm_r
        int *perm_c
        int *row_idx_int
        int *col_ptr_int
        int info
        superlu_options_t options
        SuperLUStat_t stat
        int relax
        int panel_size
        int lwork
        void *work
        int *etree
        GlobalLU_t Glu

    def __init__(self, name, *, relax=0, panel_size=0):
        super().__init__(name)
        set_default_options(&self.options)
        self.relax = relax
        self.panel_size = panel_size

        cdef int n = self.num_eqs
        assert n > 0, "Number of equations must be greater than zero"
        self.perm_r = <int*>calloc(n, sizeof(int))
        self.perm_c = <int*>calloc(n, sizeof(int))
        self.etree = <int*>calloc(n, sizeof(int))
        self.row_idx_int = <int*> calloc(self.nnz, sizeof(int))
        self.col_ptr_int = <int*> calloc(n+1, sizeof(int))


    def __dealloc__(self):
        Destroy_CompCol_Matrix(&self.A)
        Destroy_SuperMatrix_Store(&self.B)
        Destroy_SuperNode_Matrix(&self.L)
        Destroy_CompCol_Matrix(&self.U)
        StatFree(&self.stat)
        free(self.perm_r)
        free(self.perm_c)

    cpdef factor(self) :
        cdef int n = self.num_eqs

        for i in range(self.nnz):
            self.row_idx_int[i] = self.row_idx[i]
        for i in range(n+1):
            self.col_ptr_int[i] = self.col_ptr[i]

        self.options.Fact = DOFACT;  # First factorization

        # Need to some type casting here to get the correct pointers
        # for the matrix values and rhs as the Cython types are not
        # compatible with the SuperLU types, but the memory layout is
        # the same (double re, double im)
        zCreate_CompCol_Matrix(&self.A, n, n, self.nnz, <doublecomplex*>(<void*>self.values), self.row_idx_int, self.col_ptr_int, Stype_t.SLU_NC, Dtype_t.SLU_Z, Mtype_t.SLU_GE)
        zCreate_Dense_Matrix(&self.B, n, self.num_rhs, <doublecomplex*>(<void*>self.rhs), n, Stype_t.SLU_DN, Dtype_t.SLU_Z, Mtype_t.SLU_GE)

        zgssv(&self.options, &self.A, self.perm_c, self.perm_r, &self.L, &self.U, &self.B, &self.stat, &self.info)
        if self.info != 0:
            raise RuntimeError(f"Factorization failed with error code {self.info}")

    cpdef refactor(self):
        """
        Refactor the matrix after values have been changed, assuming zero pattern is the same

        Raises
        ------
        RuntimeError
            If an error occurs in KLU during refactorization and the matrix does not
            appear singular, a runtime error is raised with a message indicating the
            status code and its corresponding string.
        """
        self.options.Fact = SamePattern_SameRowPerm
        zgstrf(
            &self.options,
            &self.A,
            self.relax,
            self.panel_size,
            self.etree,
            self.work,
            self.lwork,
            self.perm_c,
            self.perm_r,
            &self.L,
            &self.U,
            &self.Glu,
            &self.stat,
            &self.info,
        )

        if self.info != 0:
            raise RuntimeError(f"Factorization failed with error code {self.info}\n", )


    cpdef const complex_t[::1] solve(self, int transpose=False, bint conjugate=False, unsigned rhs_index=0) noexcept:
        """
        Solve the matrix with options for transposing and conjugating.

        If `transpose` is False, solves the linear system :math:`Ax = b` using the
        ``Symbolic`` and ``Numeric`` objects stored by this class.

        Otherwise, solves the linear system :math:`A^T x = b` or :math:`A^H x = b`. The
        `conjugate` option is zero for :math:`A^T x = b` or non-zero for :math:`A^H x = b`.

        Parameters
        ----------
        transpose : bool
            Flag determining whether to solve the transpose of the matrix.

        conjugate : bool
            Flag determining whether to solve :math:`A^T x =b` or :math:`A^H x = b`
            for the transposed linear system.

        rhs_index : unsigned, optional
            Which rhs vector to solve for. If unset, the default rhs vector is used.

        Returns
        -------
        out : np.ndarray
            The (negative) solution vector.
        """
        if rhs_index >= self.num_rhs:
            raise ValueError(f"Invalid rhs index {rhs_index}")

        if transpose:
            zgstrs(trans_t.TRANS, &self.L, &self.U, self.perm_c, self.perm_r, &self.B, &self.stat, &self.info)
        else:
            zgstrs(trans_t.NOTRANS, &self.L, &self.U, self.perm_c, self.perm_r, &self.B, &self.stat, &self.info)

        return self.rhs_view[rhs_index]

    cpdef void solve_extra_rhs(self, int transpose=False, bint conjugate=False) noexcept:
        pass ## TODO needs fixing, probably an array of B

    @cython.boundscheck(False)
    @cython.wraparound(False)
    @cython.initializedcheck(False)
    cpdef void zgemv(self, complex_t[::1] out, unsigned rhs_index=0) noexcept:
        """
        Multiply this matrix with the rhs vector corresponding to `rhs_index`, and store the result
        in `out`.

        Performs the operation :math:`y = A x`.

        Parameters
        ----------
        out : complex_t[::1]
            The vector to store the result in.
        rhs_index : unsigned, optional
            The rhs vector to multiply this matrix with; defaults to 0.
        """
        cdef:
            int ccol
            int crow

        if rhs_index >= self.num_rhs:
            raise ValueError(f"Invalid rhs index {rhs_index}")
        x = self.rhs_view[rhs_index]

        out[:] = 0
        ccol = -1
        for i in range(self.nnz):
            if self.col_ptr[ccol+1] == i:
                ccol += 1

            crow = self.row_idx[i]

            out[ccol] = out[ccol] + x[crow] * self.values[i]
