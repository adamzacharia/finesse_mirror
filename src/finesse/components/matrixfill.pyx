"""
Functions to fill the local matrices of components.
"""

cimport numpy as np
import numpy as np
cimport cython

from finesse.cymath.complex cimport conj, cexp
from finesse.cymath.math cimport exp, sqrt, cos, sin, asin, isfinite
from finesse.cymath.homs cimport in_mask
from finesse.cymath cimport complex_t # type: np.complex128_t (i.e. double complex)

from finesse.simulations cimport BaseSimulation
from finesse.simulations.base cimport frequency_info_t, ModelData
from finesse.knm cimport KnmMatrix
from finesse.cmatrix cimport SubCCSView
from finesse.cmatrix cimport SubCCSView1DArray
from finesse.element cimport Parameter, ParameterState

from cpython.ref cimport PyObject, Py_XINCREF, Py_XDECREF
from libc.string cimport strcmp, memcpy
from libc.stdlib cimport free, calloc

cdef extern from "constants.h":
    long double PI
    double C_LIGHT
    double DEG2RAD

cdef class FillFuncWrapper:
    """
    Helper class for wrapping a C fill function that
    can be referenced from Python by objects. This
    allows a direct C call to the function from other
    cdef functions.

    Examples
    --------
    Create a C function then wrap it using this class:

    >>> cdef void c_fill(ConnectorWorkspace ptr_ws):
    >>>    cdef MirrorWorkspace ws = <MirrorWorkspace>ptr_ws
    >>>    ...
    >>>
    >>> fill = FillFuncWrapper.make_from_ptr(c_fill)
    """
    def __cinit__(self):
       self.func = NULL

    @staticmethod
    cdef FillFuncWrapper make_from_ptr(fptr_c_fill f):
        cdef FillFuncWrapper out = FillFuncWrapper()
        out.func = f
        return out

cdef class OutputFuncWrapper:
    """
    Helper class for wrapping a C fill function that
    can be referenced from Python by objects. This
    allows a direct C call to the function from other
    cdef functions.

    Examples
    --------
    Create a C function then wrap it using this class:

    >>> cdef void c_output(DetectorWorkspace ptr_ws):
    >>>    cdef PDWorkspace ws = <PDWorkspace>ptr_ws
    >>>    ...
    >>>
    >>> fill = OutputFuncWrapper.make_from_ptr(c_fill)
    """
    def __cinit__(self):
       self.func = NULL

    def __call__(self, ws):
        return self.func(ws)

    @staticmethod
    cdef OutputFuncWrapper make_from_ptr(fptr_c_output f):
        cdef OutputFuncWrapper out = OutputFuncWrapper()
        out.func = f
        return out


class Connections:
    """This is a container object for storing the connection submatrices defined by
    a component. This is used in the default case where no optimised C class is provided."""
    def __init__(self, sim):
        self.sim = sim


class ElementValues:
    """Standard Python object which is used to store an Elements Parameter values.
    This is used in the default case where no optimised C class is provided."""
    pass


cdef class BaseCValues:
    """Base class that elements should use for storing their parameter
    values. This contains a generic method for storing a pointers to the
    double parameter values, which is intialised using `setup()`.

    Each Parameter of an element should result in a double. This won't handle
    any other types of data.
    """
    def __cinit__(self):
        self.ptr = NULL
        self.N = 0

    cdef setup(self, tuple params, Py_ssize_t data_size, double** data_start):
        if self.ptr != NULL:
            raise ValueError("Memory already allocated")
        if data_start == NULL:
            raise ValueError("data_start == NULL")

        self.params = params
        self.N = data_size//sizeof(double)

        if len(self.params) != self.N:
            raise ValueError("Tuple of parameters and length of double pointers does not mactch")

        self.ptr = <double**> calloc(self.N, sizeof(double*))

        if not self.ptr:
            raise MemoryError()

        memcpy(self.ptr, data_start, data_size)

    def __dealloc__(self):
        if self.ptr != NULL:
            free(self.ptr)
            self.ptr = NULL

    cdef get_param_ptr(self, unicode name, double**ptr):
        """Get a C pointer to where an elements parameter values should be stored.

        Parameters
        ----------
        name : unicode
            Name of the parameter
        ptr : double*
            Pointer to where the parameter pointer should be stored
        """
        if self.ptr == NULL:
            raise ValueError("Value storage pointers not set")
        if ptr == NULL:
            raise ValueError("ptr is NULL")

        idx = self.params.index(name)
        if self.ptr[idx] == NULL:
            raise ValueError(f"Pointer to {name} double is NULL")

        ptr[0] = self.ptr[idx]


cdef class ElementWorkspace:
    """
    This is the most basic workspace for a model element. It keeps track of the owner element and
    its parameter values in the `self.values` object.
    """
    def __cinit__(self, *args, **kwargs):
        self.num_changing_parameters = 0
        self.chprm = NULL
        self.chprm_target = NULL
        self.chprm_lambda = NULL
        self.owner_id = -1
        self.first = True

    def __init__(self, object owner, object values=None):
        cdef:
            Parameter p
            int i
            object lmd
        self.owner = owner

        if values is None:
            self.values = ElementValues()
            self.type_c_values = None
            self.is_c_values = False
        else:
            if not isinstance(values, BaseCValues):
                raise Exception("Values object should be a derivative of BaseCValues")

            self.values = values
            self.type_c_values = type(values)
            self.is_c_values = True

            # Here we setup for fast parameter setting by storing
            # the pyobject pointers to Parameters and also a double
            # pointer to the value
            for p in owner.parameters:
                if p.is_changing:
                    self.num_changing_parameters += 1

            if self.num_changing_parameters > 0:
                self.chprm = <PyObject**> calloc(self.num_changing_parameters, sizeof(PyObject*))
                self.chprm_target = <double**> calloc(self.num_changing_parameters, sizeof(double*))
                self.chprm_lambda = <PyObject**> calloc(self.num_changing_parameters, sizeof(PyObject*))
                i = 0
                for p in owner.parameters:
                    if p.is_changing:
                        if p.state == ParameterState.Symbolic:
                            lbd = p.lambdify()
                            self.chprm_lambda[i] = <PyObject*>lbd
                            Py_XINCREF(self.chprm_lambda[i])

                        self.chprm[i] = <PyObject*>p
                        Py_XINCREF(self.chprm[i])
                        (<BaseCValues>self.values).get_param_ptr(p.name, &self.chprm_target[i])
                        i += 1

    cpdef update_parameter_values(self):
        """Updates the `self.values` container which holds the latest values
        of this elements parameters.
        """
        cdef unicode p

        if self.first or not self.is_c_values:
            # First go just fill everything.
            # This is fairly slow but robust for any python object...
            vals, _ = self.owner._eval_parameters()
            for p in vals:
                if vals[p] is not None:
                    setattr(self.values, p, vals[p])
                else:
                    setattr(self.values, p, 0)

            self.first = False

        elif self.num_changing_parameters > 0:
            # Here we do some lower level setting of parameters using pointers
            # to the workspace.value.parameter double variable to speed things up
            for i in range(self.num_changing_parameters):
                if self.chprm_target[i] == NULL or self.chprm[i] == NULL:
                    raise MemoryError()

                if (<Parameter>self.chprm[i]).state == ParameterState.Numeric:
                    self.chprm_target[i][0] = (<Parameter>self.chprm[i]).__value
                elif (<Parameter>self.chprm[i]).state == ParameterState.NONE:
                    self.chprm_target[i][0] = 0 # maybe should be NaN?
                elif (<Parameter>self.chprm[i]).state == ParameterState.Symbolic:
                    self.chprm_target[i][0] = (<object>self.chprm_lambda[i])()
                else:
                    raise ValueError("Parameter state was unexpected")


    def __dealloc__(self):
        if self.num_changing_parameters > 0:
            for i in range(self.num_changing_parameters):
                if (<Parameter>self.chprm[i]).state == ParameterState.Symbolic:
                    Py_XDECREF(self.chprm_lambda[i])

                if self.chprm[i] == NULL:
                    raise MemoryError()
                Py_XDECREF(self.chprm[i])

            if self.chprm != NULL:
                free(self.chprm)
                self.chprm = NULL
            if self.chprm_lambda != NULL:
                free(self.chprm_lambda)
                self.chprm_lambda = NULL
            if self.chprm_target != NULL:
                free(self.chprm_target)
                self.chprm_target = NULL


cdef class DetectorWorkspace(ElementWorkspace):
    def __init__(self, object owner, object sims, object values=None):
        super().__init__(owner, values)
        self.sims = np.array(sims)

    cpdef get_output(self):
        self.update_parameter_values()
        if self.fn_c is not None:
            return self.fn_c.func(self)
        elif self.fn_py is not None:
            return self.fn_py(self)
        else:
            return None

    def set_output_fn(self, callback):
        if type(callback) is OutputFuncWrapper:
            self.fn_c = callback
        elif callable(callback):
            self.fn_py = callback
        else:
            raise ValueError(f"Callback function {callback} wasn't of type OutputFuncWrapper or a callable object")


cdef class MaskedDetectorWorkspace(DetectorWorkspace):
    """Specialised workspace for detectors which support masking of modes.

    This workspace provides a `mode_indices` C pointer (only accessible from
    other Cython code) which stores the non-masked HOM indices. This array
    will be initialised via a call to `setup_mask` - something which should be
    performed in the _get_workspace method of the relevant detector.

    If the detector mask is empty (i.e. no modes are being masked) then the
    `mode_indices` pointer will be NULL - i.e. attributes of this workspace
    should only be used if `has_mask` is True. This will all be taken care of
    in the relevant _get_workspace methods where masked output functions are
    only used if the detector is being masked.
    """
    def __init__(self, owner, sims):
        super().__init__(owner, sims)

        self.mode_indices = NULL
        self.num_HOMs = 0
        self.has_mask = False

    def __dealloc__(self):
        if self.mode_indices != NULL:
            free(self.mode_indices)
            self.mode_indices = NULL

    @cython.boundscheck(False)
    @cython.wraparound(False)
    @cython.initializedcheck(False)
    cpdef void setup_mask(self, BaseSimulation sim):
        cdef:
            int[:, ::1] mask
            Py_ssize_t N
            Py_ssize_t count = 0

            int n, m

        self.has_mask = self.owner.has_mask
        if not self.has_mask:
            # Not strictly necessary but in case someone accidentally
            # accesses num_HOMs for detector with empty mask array then
            # the num_HOMs value here will be correct
            self.num_HOMs = sim.nhoms
            return

        mask = self.owner.mask
        N = mask.shape[0]
        self.num_HOMs = sim.nhoms - N
        self.mode_indices = <Py_ssize_t*> calloc(self.num_HOMs, sizeof(Py_ssize_t))

        for i in range(sim.model_data.num_HOMs):
            n = sim.homs_view[i][0]
            m = sim.homs_view[i][1]

            if not in_mask(n, m, mask):
                self.mode_indices[count] = i
                count += 1



cdef class ConnectorWorkspace(ElementWorkspace):
    """
    This workspace represents the basic container for storing details
    for modelling Connector elements - those which form edges and nodes
    in a model.
    """
    def __init__(self, object owner, BaseSimulation sim, bint refill, object connections=None, object values=None):
        super().__init__(owner, values)
        self.fn_c = None
        self.fn_py = None
        self.fn_rhs_c = None
        self.fn_rhs_py = None
        self.refill = refill
        self.sim = sim
        self.connections = connections or Connections(sim)
        self.connection_settings = {}

    #def __dealloc__(self):
        # FIXME some strange behaviour happening here at times -> owner
        #       seems to be invalid in certain situations
        #if hasattr(self.owner, "_clear_sim_abcd_cache"):
        #    self.owner._clear_sim_abcd_cache()

    def set_fill_fn(self, callback):
        """ This sets the callback function that will be used by the model to
        fill the matrix elements. This can either be a Python function, which
        accepts a
        """
        if type(callback) is FillFuncWrapper:
            self.fn_c = callback
        else:
            self.fn_py = callback

        self.callback_flag = <ConnectorCallbacks> (self.callback_flag | ConnectorCallbacks.FILL_MATRIX)

    def set_fill_rhs_fn(self, callback):
        """ This sets the callback function that will be used by the model to
        fill the RHS vector elements. This can either be a Python function, which
        accepts a
        """
        if type(callback) is FillFuncWrapper:
            self.fn_rhs_c = callback
        elif callable(callback):
            self.fn_rhs_py = callback
        else:
            raise ValueError(f"Callback {callback} should be callable or a FillFuncWrapper")

        self.callback_flag = <ConnectorCallbacks> (self.callback_flag | ConnectorCallbacks.FILL_RHS)
