from cpython.ref cimport PyObject
from finesse.simulations.simulation cimport BaseSimulation

from .cyexpr cimport (
    cy_expr,
    cy_expr_new,
    cy_expr_init,
    cy_expr_free,
    cy_expr_eval,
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
        readonly BaseSimulation sim # simulation object this workspace is attached to
        readonly bint _unique_element # Only a single element of this type can be added to a model
        readonly object owner # Model element that owns this workspace
        public int owner_id # Owner's id for this particular simualation
        readonly object values
        bint is_c_values
        type type_c_values
        int num_changing_parameters
        PyObject** chprm
        double** chprm_target
        cy_expr** chprm_expr # Compiled changing symbolic expressions array
        bint first

    cpdef int compile_cy_exprs(self) except -1
    cpdef update_parameter_values(self)


cdef class RelaxingWorkspace(ElementWorkspace):
    cpdef str status(self)
    cpdef bint converged(self)
    cpdef update_step(self, int step)
    cpdef on_failed_step(self, int step)
    cpdef end_step(self, int step)


cdef class TemporalQuasiStaticWorkspace(ElementWorkspace):
    cpdef str status(self)
    cpdef float time(self)
    cpdef float set_time_step(self, float dt)
    cpdef initialise(self)
    cpdef update_before_step(self)
    cpdef step_forward(self)
    cpdef get_state(self)
