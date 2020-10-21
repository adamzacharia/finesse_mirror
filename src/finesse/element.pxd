from cpython.ref cimport PyObject

from finesse.parameter cimport (
    Parameter,
    ParameterState,
    GeometricParameter,
)


cdef class BaseCValues:
    cdef:
        Py_ssize_t N
        double **ptr
        tuple params

    cdef setup(self, tuple params, Py_ssize_t data_size, double** data_start)
    cdef get_param_ptr(self, unicode name, double**ptr)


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
