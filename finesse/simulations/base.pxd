cimport numpy as np

from finesse.cmath cimport complex_t

cdef struct NodeInfoEntry:
    Py_ssize_t index
    Py_ssize_t rhs_index
    Py_ssize_t freq_index
    Py_ssize_t nfreqs
    Py_ssize_t nhoms


cdef class BaseSimulation:
    """
    Base Simulation class for executing a model.

    The `Simulation` class uses the :class:`.Model` to build
    and fill the sparse matrix and is used as a reference for
    detectors to compute outputs to return to the user.

    .. note::
        Instances of this class **cannot** be copied, they are generated
        from and operate on a :class:`.Model` object in a particular
        built state.

    .. note::
        The module :mod:`pickle` **cannot** be used on instances of this class.
    """
    cdef:
        unicode _name
        object _model

        list _to_update
        readonly bint is_audio

        np.ndarray _input_frequencies
        list _frequencies
        dict _frequency_map
        int _Nf

        int[:, ::1] _HOMs
        int _Nhom

        tuple _components
        tuple _detectors
        dict _initial_filled

        public dict _submatrices

        # NOTE assuming Python version >= 3.7 so that dicts are ordered as a language feature,
        #      replace with OrderedDicts if we are targetting v3.6 as minimum
        dict _nodes
        public dict _node_info
        NodeInfoEntry* _c_node_info

        public np.ndarray out
        complex_t[::1] out_view

        public list _edge_owners
        list _fill_rhs
        list _compute_knm_matrices
        list _set_gouy_phases

    ### NOTE: the ordering of these declarations MUST NOT be changed without changing the
    ###       order of the definitions in the corresponding base.pyx file

    cpdef Py_ssize_t findex(self, object node, Py_ssize_t freq)
    cdef Py_ssize_t findex_fast(self, Py_ssize_t node_id, Py_ssize_t freq) nogil

    cpdef Py_ssize_t field(self, object node, Py_ssize_t freq=?, Py_ssize_t hom=?)
    cdef Py_ssize_t field_fast(self, Py_ssize_t node_id, Py_ssize_t freq=?, Py_ssize_t hom=?) nogil

    cpdef complex_t get_DC_out(self, object node, Py_ssize_t freq=?, Py_ssize_t hom=?)
    cdef complex_t get_DC_out_fast(self, Py_ssize_t node_id, Py_ssize_t freq=?, Py_ssize_t hom=?) nogil

    cpdef Py_ssize_t node_id(self, object node)

    cpdef run(self, bint zero_rhs=?, bint fill_rhs=?, bint fill_matrix=?)
