from cpython.ref cimport PyObject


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

cdef construct_grids(dict kwargs)

cdef class Parameter:
    cdef:
        object __value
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

    cdef void update_abcd_matrices(self)
    cdef void set_double_value(self, double value)


cdef class ElementWorkspace:
    cdef:
        readonly object owner # Model element that owns this workspace
        public int owner_id # Owner's id for this particular simualation
        readonly object values
        bint is_c_values
        type type_c_values
        int num_changing_parameters
        PyObject** chprm
        double** chprm_target
        PyObject** chprm_lambda # PyObject*[num_changing_parameters]
        bint first

    cpdef update_parameter_values(self)


cdef class BaseCValues:
    cdef:
        Py_ssize_t N
        double **ptr
        tuple params

    cdef setup(self, tuple params, Py_ssize_t data_size, double** data_start)
    cdef get_param_ptr(self, unicode name, double**ptr)
