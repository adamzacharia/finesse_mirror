cpdef enum Rebuild:
    NA = 1,
    PlaneWave = 2,
    Frequencies = 4,
    HOM = 8

cpdef enum ParameterState:
    Numeric = 1,
    Unresolved = 2,
    Symbolic = 3,
    NONE =  4


cdef class Parameter:
    cdef:
        object __value
        double __cvalue
        str __units
        str __name
        str __full_name
        str __description
        Rebuild __rebuild_flag
        bint __is_tunable
        object __weakref__
        type __component_type
        public object __component
        public bint _locked
        readonly list external_setters # If set the value of this parameter is being set by some other external element and should not be user settable
        readonly ParameterState state
        object __validator
        object __post_setter
        bint __resolving

    cdef __cdeepcopy__(self, Parameter new, dict memo)
    cdef __update_state(self)
    cdef bint _is_changing(self)
    cdef _get_value(self)
    cdef _set_value(self, value)
    cdef int set_double_value(self, double value) except -1


cdef class GeometricParameter(Parameter):
    cdef:
        bint is_nr

    cdef void update_abcd_matrices(self)
    cdef int set_double_value(self, double value) except -1
