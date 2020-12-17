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
        readonly ParameterState state
        object __validator
        object __post_setter
        bint __resolving

    cdef __cdeepcopy__(self, Parameter new, dict memo)
    cdef __update_state(self)
    cdef _get_value(self)
    cdef void _set_value(self, value)
    cdef void set_double_value(self, double value)


cdef class GeometricParameter(Parameter):
    cdef:
        bint is_nr

        # An array of pointers to changing ABCD matrix
        # elements dependent upon this parameter
        #cy_expr** dep_abcd_elements

    cdef void update_abcd_matrices(self)
    cdef void set_double_value(self, double value)
