#cython: profile=True, boundscheck=False, wraparound=False, initializedcheck=False

"""
Functions to fill the local matrices of components.
"""

cimport numpy as np
import numpy as np
cimport cython
from scipy.special import jn

from finesse.cmath.cmath cimport conj, cexp
from finesse.cmath.cmath cimport exp, sqrt, cos, sin, asin
from finesse.cmath.cmath cimport isfinite
from finesse.cmath cimport complex_t # type: np.complex128_t (i.e. double complex)
from finesse.cmath cimport Math # namespace of common mathematical routines

from finesse.simulations cimport BaseSimulation
from finesse.simulations.base cimport frequency_info_t, ModelData
from finesse.knm cimport KnmMatrix
from finesse.cmatrix cimport SubCCSView
from finesse.cmatrix cimport SubCCSView1DArray
from finesse.element cimport Parameter, ParameterState

from cpython.ref cimport PyObject, Py_XINCREF, Py_XDECREF
from libc.string cimport strcmp, memcpy
from libc.stdlib cimport free, calloc

ctypedef (double*,) ptr_tuple_1
ctypedef (double*, double*) ptr_tuple_2
ctypedef (double*, double*, double*) ptr_tuple_3
ctypedef (double*, double*, double*, double*) ptr_tuple_4
ctypedef (double*, double*, double*, double*, double*) ptr_tuple_5
ctypedef (double*, double*, double*, double*, double*, double*) ptr_tuple_6
ctypedef (double*, double*, double*, double*, double*, double*, double*) ptr_tuple_7
ctypedef (double*, double*, double*, double*, double*, double*, double*, double*) ptr_tuple_8
ctypedef (double*, double*, double*, double*, double*, double*, double*, double*, double*) ptr_tuple_9
ctypedef (double*, double*, double*, double*, double*, double*, double*, double*, double*, double*) ptr_tuple_10
ctypedef (double*, double*, double*, double*, double*, double*, double*, double*, double*, double*, double*) ptr_tuple_11

cpdef enum ConnectorCallbacks:
    FILL_MATRIX = 1,
    FILL_RHS = 2

cpdef enum ConnectionSetting:
    DISABLED = 0,
    DIAGONAL = 1,
    MATRIX = 2

ctypedef object (*fptr_c_fill)(ConnectorWorkspace)

cdef class FillFuncWrapper:
    """
    Helper class for wrapping a C fill function that
    can be referenced from Python by objects. This
    allows a direct C call to the function from other
    cdef functions.

    Example
    -------
    Create a C function then wrap it using this class:

    >>>> cdef void c_fill(ConnectorWorkspace ptr_ws):
    >>>>    cdef MirrorWorkspace ws = <MirrorWorkspace>ptr_ws
    >>>>    ...
    >>>>
    >>>> fill = FillFuncWrapper.make_from_ptr(c_fill)
    """
    cdef fptr_c_fill func

    def __cinit__(self):
       self.func = NULL

    @staticmethod
    cdef FillFuncWrapper make_from_ptr(fptr_c_fill f):
        cdef FillFuncWrapper out = FillFuncWrapper()
        out.func = f
        return out

ctypedef object (*fptr_c_output)(DetectorWorkspace)

cdef class OutputFuncWrapper:
    """
    Helper class for wrapping a C fill function that
    can be referenced from Python by objects. This
    allows a direct C call to the function from other
    cdef functions.

    Example
    -------
    Create a C function then wrap it using this class:

    >>>> cdef void c_output(DetectorWorkspace ptr_ws):
    >>>>    cdef PDWorkspace ws = <PDWorkspace>ptr_ws
    >>>>    ...
    >>>>
    >>>> fill = OutputFuncWrapper.make_from_ptr(c_fill)
    """
    cdef fptr_c_output func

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
    cdef:
        Py_ssize_t N
        double **ptr
        tuple params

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
    cdef:
        readonly object owner # Model element that owns this workspace
        public int owner_id # Owner's id for this particular simualation
        readonly object values
        bint is_c_values # True if the Values container is an optimised C version
        type type_c_values # Type of optimised C value container
        Py_ssize_t num_changing_parameters
        PyObject** chprm # PyObject*[num_changing_parameters]
        double** chprm_target # double*[num_changing_parameters]
        PyObject** chprm_lambda # PyObject*[num_changing_parameters]
        bint first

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
    cdef:
        OutputFuncWrapper fn_c  # C output function
        object fn_py  # Python output function
        readonly BaseSimulation[:] sims
        np.flatiter flatiter

    def __init__(self, object owner, object sims, object values=None):
        super().__init__(owner, values)
        self.sims = np.array(sims)

    cdef get_output(self):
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


cdef class ConnectorWorkspace(ElementWorkspace):
    """
    This workspace represents the basic container for storing details
    for modelling Connector elements - those which form edges and nodes
    in a model.
    """
    cdef:
        readonly object connections
        FillFuncWrapper fn_c  # C fill function
        object fn_py  # Python fill function
        FillFuncWrapper fn_rhs_c  # C fill function
        object fn_rhs_py  # Python fill function
        readonly bint refill # Should this matrix be refilled continuously
        readonly BaseSimulation sim
        readonly ConnectorCallbacks callback_flag
        readonly dict connection_settings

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

cdef struct space_connections:
    PyObject** P1i_P2o
    PyObject** P2i_P1o # 1D array of SubCCSViews

cdef class SpaceConnections:
    cdef public:
        int P1i_P2o_idx
        int P2i_P1o_idx
        int SIGPHS_P1o_idx
        int SIGPHS_P2o_idx
    cdef readonly:
        SubCCSView1DArray P1i_P2o
        SubCCSView1DArray P2i_P1o
        SubCCSView1DArray SIGPHS_P1o
        SubCCSView1DArray SIGPHS_P2o
    cdef:
        space_connections ptrs

    def __cinit__(self, BaseSimulation sim):
        # Only 1D arrays of views as spaces don't
        # couple frequencies together.
        Nf = sim.num_frequencies
        self.P1i_P2o = SubCCSView1DArray(sim.num_frequencies)
        self.P2i_P1o = SubCCSView1DArray(sim.num_frequencies)
        self.SIGPHS_P1o = SubCCSView1DArray(sim.num_frequencies)
        self.SIGPHS_P2o = SubCCSView1DArray(sim.num_frequencies)

        self.ptrs.P1i_P2o = <PyObject**>self.P1i_P2o.views
        self.ptrs.P2i_P1o = <PyObject**>self.P2i_P1o.views

cdef class SpaceValues(BaseCValues):
    cdef public:
        double L
        double nr
        double gouy_x
        double gouy_y

    def __init__(self):
        cdef ptr_tuple_4 ptr = (&self.L, &self.nr, &self.gouy_x, &self.gouy_y)
        cdef tuple params = ("L","nr","gouy_x","gouy_y")
        self.setup(params, sizeof(ptr), <double**>&ptr)


cdef class SpaceWorkspace(ConnectorWorkspace):
    cdef:
        SpaceConnections sc
        public double lambda0
        public bint zero_tem00_gouy
        public double EPSILON0_C
        np.ndarray a
        complex_t* couplings
        SpaceValues sv

    def __init__(self, object owner, BaseSimulation sim, bint refill):
        super().__init__(owner, sim, refill, SpaceConnections(sim), SpaceValues())
        # Here we cast connections and values to a non-specific object
        # so the fill functions don't have to and cython can optimise better
        self.sc = self.connections
        self.sv = self.values
        self.couplings = <complex_t*> calloc(sim.nhoms, sizeof(complex_t))
        self.a = np.asarray(<complex_t[:sim.nhoms]>self.couplings)

    def __dealloc__(self):
        if self.couplings:
            free(self.couplings)

cdef class ModulatorWorkspace(ConnectorWorkspace):
    cdef public:
        np.ndarray Is
        KnmMatrix K12
        KnmMatrix K21
        np.ndarray K12_loss
        np.ndarray K21_loss

        dict knm_matrices
        dict knm_losses
        dict coupling_orders

    def __init__(self, object owner, BaseSimulation sim, bint refill):
        super().__init__(owner, sim, refill, Connections(sim))


cdef struct laser_connections:
    # 1D array of SubCCSViews
    PyObject** SIGAMP_P1o
    PyObject** SIGFRQ_P1o
    PyObject** SIGPHS_P1o


cdef class LaserConnections:
    cdef public:
        int SIGAMP_P1o_idx
        int SIGFRQ_P1o_idx
        int SIGPHS_P1o_idx

    cdef readonly:
        SubCCSView1DArray SIGAMP_P1o
        SubCCSView1DArray SIGFRQ_P1o
        SubCCSView1DArray SIGPHS_P1o
    cdef:
        laser_connections ptrs

    def __cinit__(self, BaseSimulation sim):
        # Only 1D arrays of views as lasers don't
        # couple frequencies together.
        Nf = sim.num_frequencies
        self.SIGAMP_P1o = SubCCSView1DArray(sim.num_frequencies)
        self.SIGFRQ_P1o = SubCCSView1DArray(sim.num_frequencies)
        self.SIGPHS_P1o = SubCCSView1DArray(sim.num_frequencies)

        self.ptrs.SIGAMP_P1o = <PyObject**>self.SIGAMP_P1o.views
        self.ptrs.SIGFRQ_P1o = <PyObject**>self.SIGFRQ_P1o.views
        self.ptrs.SIGPHS_P1o = <PyObject**>self.SIGPHS_P1o.views


cdef class LaserValues(BaseCValues):
    cdef public:
        double P
        double phase
        double f

    def __init__(self):
        cdef ptr_tuple_3 ptr = (&self.P, &self.phase, &self.f)
        cdef tuple params = ("P","phase","f")
        self.setup(params, sizeof(ptr), <double**>&ptr)


cdef class LaserWorkspace(ConnectorWorkspace):
    cdef public:
        np.ndarray Is
        Py_ssize_t fsrc_car_idx
        Py_ssize_t fcar_sig_sb_idx[2]
        dict power_coeffs
        Py_ssize_t node_id
        LaserValues v
        LaserConnections lc
        complex_t PIj_2

    def __init__(self, object owner, BaseSimulation sim, bint refill):
        super().__init__(owner, sim, refill, LaserConnections(sim), LaserValues())
        self.v = <LaserValues?>self.values
        self.lc = <LaserConnections?>self.connections
        self.PIj_2 = PI*0.5j

cdef class MirrorValues(BaseCValues):
    cdef public:
        double R
        double T
        double L
        double phi
        double Rcx
        double Rcy
        double xbeta
        double ybeta
        double mass
        double signal_gain

    def __init__(self):
        cdef ptr_tuple_10 ptr = (&self.R, &self.T, &self.L, &self.phi, &self.Rcx, &self.Rcy, &self.xbeta, &self.ybeta, &self.mass, &self.signal_gain)
        cdef tuple params = ("R","T","L","phi","Rcx","Rcy","xbeta","ybeta","mass","signal_gain")
        self.setup(params, sizeof(ptr), <double**>&ptr)


cdef struct mirror_connections:
    PyObject** P1i_P1o
    PyObject** P1i_P2o
    PyObject** P2i_P1o
    PyObject** P2i_P2o

    PyObject** SIGPHS_Z
    PyObject** P1i_Z
    PyObject** P1o_Z
    PyObject** P2i_Z
    PyObject** P2o_Z
    PyObject** Z_P1o
    PyObject** Z_P2o

cdef class MirrorConnections:
    cdef public:
        int P1i_P1o_idx
        int P2i_P2o_idx
        int P1i_P2o_idx
        int P2i_P1o_idx
        int SIGPHS_P1o_idx
        int SIGPHS_P2o_idx
        int SIGPHS_Z_idx
        int P1i_Z_idx, P2i_Z_idx, P1o_Z_idx, P2o_Z_idx
        int Z_P1o_idx, Z_P2o_idx

    cdef readonly:
        SubCCSView1DArray P1i_P1o
        SubCCSView1DArray P2i_P2o
        SubCCSView1DArray P1i_P2o
        SubCCSView1DArray P2i_P1o
        SubCCSView1DArray SIGPHS_Z
        SubCCSView1DArray P1i_Z
        SubCCSView1DArray P1o_Z
        SubCCSView1DArray P2i_Z
        SubCCSView1DArray P2o_Z
        SubCCSView1DArray Z_P1o
        SubCCSView1DArray Z_P2o
    cdef:
        mirror_connections conn_ptrs

    def __cinit__(self, BaseSimulation sim):
        # Only 1D arrays of views as spaces don't
        # couple frequencies together.
        Nf = sim.num_frequencies
        self.P1i_P1o = SubCCSView1DArray(sim.num_frequencies)
        self.P2i_P2o = SubCCSView1DArray(sim.num_frequencies)
        self.P1i_P2o = SubCCSView1DArray(sim.num_frequencies)
        self.P2i_P1o = SubCCSView1DArray(sim.num_frequencies)
        self.P1i_Z = SubCCSView1DArray(sim.num_frequencies)
        self.P1o_Z = SubCCSView1DArray(sim.num_frequencies)
        self.P2i_Z = SubCCSView1DArray(sim.num_frequencies)
        self.P2o_Z = SubCCSView1DArray(sim.num_frequencies)
        self.Z_P1o = SubCCSView1DArray(sim.num_frequencies)
        self.Z_P2o = SubCCSView1DArray(sim.num_frequencies)
        self.SIGPHS_Z = SubCCSView1DArray(sim.num_frequencies)

        self.conn_ptrs.P1i_P1o = <PyObject**>self.P1i_P1o.views
        self.conn_ptrs.P2i_P2o = <PyObject**>self.P2i_P2o.views
        self.conn_ptrs.P1i_P2o = <PyObject**>self.P1i_P2o.views
        self.conn_ptrs.P2i_P1o = <PyObject**>self.P2i_P1o.views
        self.conn_ptrs.P1i_Z = <PyObject**>self.P1i_Z.views
        self.conn_ptrs.P2i_Z = <PyObject**>self.P2i_Z.views
        self.conn_ptrs.P1o_Z = <PyObject**>self.P1o_Z.views
        self.conn_ptrs.P2o_Z = <PyObject**>self.P2o_Z.views
        self.conn_ptrs.Z_P1o = <PyObject**>self.Z_P1o.views
        self.conn_ptrs.Z_P2o = <PyObject**>self.Z_P2o.views
        self.conn_ptrs.SIGPHS_Z = <PyObject**>self.SIGPHS_Z.views

cdef class MirrorWorkspace(ConnectorWorkspace):
    cdef public:
        np.ndarray Is
        KnmMatrix K11
        KnmMatrix K12
        KnmMatrix K21
        KnmMatrix K22
        np.ndarray K11_loss
        np.ndarray K12_loss
        np.ndarray K21_loss
        np.ndarray K22_loss
        dict knm_matrices
        dict knm_losses
        dict _prev_bh
        Py_ssize_t car_p1o_rhs_idx, car_p1i_rhs_idx
        Py_ssize_t car_p2o_rhs_idx, car_p2i_rhs_idx
        Py_ssize_t car_p_num_hom
    cdef:
        MirrorValues mv
        MirrorConnections mc

    def __init__(self, owner, sim, refill):
        super().__init__(
            owner,
            sim,
            refill,
            MirrorConnections(sim),
            MirrorValues()
        )
        self.mc = self.connections
        self.mv = self.values
        if sim.DC is not None:
            self.car_p1o_rhs_idx = sim.DC.node_info[owner.p1.o]['rhs_index']
            self.car_p2o_rhs_idx = sim.DC.node_info[owner.p2.o]['rhs_index']
            self.car_p1i_rhs_idx = sim.DC.node_info[owner.p1.i]['rhs_index']
            self.car_p2i_rhs_idx = sim.DC.node_info[owner.p2.i]['rhs_index']
            self.car_p_num_hom = sim.DC.node_info[owner.p1.o]['nhoms']

cdef class BeamsplitterConnections:
    cdef public:
        Py_ssize_t P1i_P2o_idx
        Py_ssize_t P2i_P1o_idx
        Py_ssize_t P3i_P4o_idx
        Py_ssize_t P4i_P3o_idx
        Py_ssize_t P1i_P3o_idx
        Py_ssize_t P3i_P1o_idx
        Py_ssize_t P2i_P4o_idx
        Py_ssize_t P4i_P2o_idx
        Py_ssize_t SIGPHS_Z_idx
        Py_ssize_t P1i_Z_idx
        Py_ssize_t P1o_Z_idx
        Py_ssize_t P2i_Z_idx
        Py_ssize_t P2o_Z_idx
        Py_ssize_t P3i_Z_idx
        Py_ssize_t P3o_Z_idx
        Py_ssize_t P4i_Z_idx
        Py_ssize_t P4o_Z_idx
        Py_ssize_t Z_P1o_idx
        Py_ssize_t Z_P2o_idx
        Py_ssize_t Z_P3o_idx
        Py_ssize_t Z_P4o_idx

        SubCCSView1DArray P1i_P2o
        SubCCSView1DArray P2i_P1o
        SubCCSView1DArray P3i_P4o
        SubCCSView1DArray P4i_P3o
        SubCCSView1DArray P1i_P3o
        SubCCSView1DArray P3i_P1o
        SubCCSView1DArray P2i_P4o
        SubCCSView1DArray P4i_P2o

        SubCCSView1DArray SIGPHS_Z
        SubCCSView1DArray P1i_Z
        SubCCSView1DArray P1o_Z
        SubCCSView1DArray P2i_Z
        SubCCSView1DArray P2o_Z
        SubCCSView1DArray P3i_Z
        SubCCSView1DArray P3o_Z
        SubCCSView1DArray P4i_Z
        SubCCSView1DArray P4o_Z
        SubCCSView1DArray Z_P1o
        SubCCSView1DArray Z_P2o
        SubCCSView1DArray Z_P3o
        SubCCSView1DArray Z_P4o

    def __cinit__(self, BaseSimulation sim):
        # Only 1D arrays of views as spaces don't
        # couple frequencies together.
        Nf = sim.num_frequencies
        self.P1i_P2o = SubCCSView1DArray(sim.num_frequencies)
        self.P2i_P1o = SubCCSView1DArray(sim.num_frequencies)
        self.P3i_P4o = SubCCSView1DArray(sim.num_frequencies)
        self.P4i_P3o = SubCCSView1DArray(sim.num_frequencies)
        self.P1i_P3o = SubCCSView1DArray(sim.num_frequencies)
        self.P3i_P1o = SubCCSView1DArray(sim.num_frequencies)
        self.P2i_P4o = SubCCSView1DArray(sim.num_frequencies)
        self.P4i_P2o = SubCCSView1DArray(sim.num_frequencies)

        self.P1i_Z = SubCCSView1DArray(sim.num_frequencies)
        self.P1o_Z = SubCCSView1DArray(sim.num_frequencies)
        self.P2i_Z = SubCCSView1DArray(sim.num_frequencies)
        self.P2o_Z = SubCCSView1DArray(sim.num_frequencies)
        self.P3i_Z = SubCCSView1DArray(sim.num_frequencies)
        self.P3o_Z = SubCCSView1DArray(sim.num_frequencies)
        self.P4i_Z = SubCCSView1DArray(sim.num_frequencies)
        self.P4o_Z = SubCCSView1DArray(sim.num_frequencies)

        self.Z_P1o = SubCCSView1DArray(sim.num_frequencies)
        self.Z_P2o = SubCCSView1DArray(sim.num_frequencies)
        self.Z_P3o = SubCCSView1DArray(sim.num_frequencies)
        self.Z_P4o = SubCCSView1DArray(sim.num_frequencies)

        self.SIGPHS_Z = SubCCSView1DArray(sim.num_frequencies)

cdef class BeamsplitterValues(BaseCValues):
    cdef public:
        double R
        double T
        double L
        double phi
        double Rcx
        double Rcy
        double xbeta
        double ybeta
        double mass
        double signal_gain
        double alpha

    def __init__(self):
        cdef ptr_tuple_11 ptr = (&self.R, &self.T, &self.L, &self.phi, &self.Rcx, &self.Rcy, &self.xbeta, &self.ybeta, &self.mass, &self.signal_gain, &self.alpha)
        cdef tuple params = ("R","T","L","phi","Rcx","Rcy","xbeta","ybeta","mass","signal_gain","alpha")
        self.setup(params, sizeof(ptr), <double**>&ptr)

cdef class BeamsplitterWorkspace(ConnectorWorkspace):
    cdef public:
        np.ndarray Is
        KnmMatrix K12
        KnmMatrix K21
        KnmMatrix K13
        KnmMatrix K31
        KnmMatrix K24
        KnmMatrix K42
        KnmMatrix K34
        KnmMatrix K43

        np.ndarray K12_loss
        np.ndarray K21_loss
        np.ndarray K13_loss
        np.ndarray K31_loss
        np.ndarray K24_loss
        np.ndarray K42_loss
        np.ndarray K34_loss
        np.ndarray K43_loss

        double cos_alpha
        double cos_alpha_2
        double nr1
        double nr2

        dict knm_matrices
        dict knm_losses
        dict _prev_bh
        Py_ssize_t car_p1o_rhs_idx, car_p1i_rhs_idx
        Py_ssize_t car_p2o_rhs_idx, car_p2i_rhs_idx
        Py_ssize_t car_p3o_rhs_idx, car_p3i_rhs_idx
        Py_ssize_t car_p4o_rhs_idx, car_p4i_rhs_idx
        Py_ssize_t car_p_num_hom
    cdef:
        BeamsplitterValues bv
        BeamsplitterConnections bc

    def __init__(self, owner, sim, refill):
        super().__init__(
            owner,
            sim,
            refill,
            BeamsplitterConnections(sim),
            BeamsplitterValues()
        )
        self.bc = self.connections
        self.bv = self.values
        if sim.DC is not None:
            self.car_p1o_rhs_idx = sim.DC.node_info[owner.p1.o]['rhs_index']
            self.car_p1i_rhs_idx = sim.DC.node_info[owner.p1.i]['rhs_index']
            self.car_p2o_rhs_idx = sim.DC.node_info[owner.p2.o]['rhs_index']
            self.car_p2i_rhs_idx = sim.DC.node_info[owner.p2.i]['rhs_index']
            self.car_p3o_rhs_idx = sim.DC.node_info[owner.p3.o]['rhs_index']
            self.car_p3i_rhs_idx = sim.DC.node_info[owner.p3.i]['rhs_index']
            self.car_p4o_rhs_idx = sim.DC.node_info[owner.p4.o]['rhs_index']
            self.car_p4i_rhs_idx = sim.DC.node_info[owner.p4.i]['rhs_index']
            self.car_p_num_hom = sim.DC.node_info[owner.p1.o]['nhoms']
            assert((
                sim.DC.node_info[owner.p1.o]['nhoms'] ==
                sim.DC.node_info[owner.p2.o]['nhoms'] ==
                sim.DC.node_info[owner.p3.o]['nhoms'] ==
                sim.DC.node_info[owner.p4.o]['nhoms'] ==
                sim.DC.node_info[owner.p1.i]['nhoms'] ==
                sim.DC.node_info[owner.p2.i]['nhoms'] ==
                sim.DC.node_info[owner.p3.i]['nhoms'] ==
                sim.DC.node_info[owner.p4.i]['nhoms']

                )
            )


cdef extern from "stdlib.h" nogil:
    void  free(void* ptr)
    void* calloc(size_t num, size_t size)


cdef extern from "../constants.h":
    long double PI
    double C_LIGHT
    double DEG2RAD


mirror_fill = FillFuncWrapper.make_from_ptr(c_mirror_fill)
cdef object c_mirror_fill(ConnectorWorkspace cws):
    r"""
    Fills the sub-matrix of the interferometer matrix held by `sim`, corresponding
    to the `mirror` component.

    A light field :math:`E_{\mathrm{in}}` reflected by a mirror is in general changed in phase
    and amplitude (in the plane-wave picture):

    .. math::
        E_{\mathrm{refl}} = r\exp{\left(i\varphi\right)} E_{\mathrm{in}},

    where :math:`r` is the amplitude reflectance of the mirror and :math:`\varphi = 2kx` the
    phase shift acquired by the propagation towards and back from the mirror (:math:`x` is the
    displacement from the reference plane - see :numref:`fig_mirror_couplings`).

    .. _fig_mirror_couplings:
    .. figure:: ../images/mirror.*
        :align: center

        Field couplings at mirror with a representation of the reference plane.

    The tuning :math:`\phi` gives the displacement of the mirror expressed in radians, with respect
    to the reference plane. A tuning of :math:`\phi = 2\pi` represents a displacement of the mirror,
    :math:`x_m - x_0` on :numref:`fig_mirror_couplings`, by one carrier wavelength :math:`x = \lambda_0`.

    A certain displacement results in different phase shifts for light fields with different frequencies. The
    phase shift a general field acquires at the reflection on the front surface of the mirror can be written
    as:

    .. math::
        \varphi = 2\phi\frac{\omega}{\omega_0},

    where :math:`omega` is the angular frequency of the reflected light. If a second light beam hits the mirror
    from the other direction, the phase change :math:`\varphi_2` with respect to the same tuning would be:

    .. math::
        \varphi_2 = -\varphi.

    The tuning of a mirror (or beam splitter) does not represent a change in the path length but a change in the
    position of the component. The transmitted light is thus not affected by the tuning of the mirror. Only the
    phase shift of :math:`\pi/2` for every transmission has to be taken into account:

    .. math::
        E_{\mathrm{trans}} = i t E_{\mathrm{in}},

    with :math:`t` as the amplitude transmittance of the mirror.

    Putting all this together, for each frequency light field :math:`f` in the interferometer, the following
    quantities are computed in general (including higher-order spatial modes) for the field couplings,

    .. math::
        \begin{array}{l}
            m_{11} = r K_{11} \exp{\left(i 2\phi \left(1 + \frac{f}{f_0}\right) \right)},\\
            m_{22} = r K_{22} \exp{\left(-i 2\phi \left(1 + \frac{f}{f_0}\right) \right)},\\
            m_{12} = it K_{12},\\
            m_{21} = it K_{21},
        \end{array}

    where :math:`K_{\mathrm{ij}}` are the scattering matrices for each direction (see
    :ref:`scatter_matrices`). Here, each :math:`m_{\mathrm{ij}}` term now represents a
    vector of the couplings of all higher-order spatial mode fields present.
    """
    cdef:
        MirrorWorkspace ws = <MirrorWorkspace>cws
        # TODO these can all be computed in the workspace init
        double f0 = C_LIGHT / ws.sim.model_data.lambda0
        double k0 = 2 * PI / ws.sim.model_data.lambda0

        complex_t _it = 1.0j * sqrt(ws.mv.T)
        double _r = sqrt(ws.mv.R)

        complex_t long_to_field = 1j * k0 * _r * ws.sim.model_data.x_scale

        double phi = Math.radians(ws.mv.phi)
        double phase_shift
        double phi_c
        double f_car
        complex_t _tuning
        complex_t _ctuning

        Py_ssize_t _i
        const complex_t* c_p1_i
        const complex_t* c_p2_i
        const complex_t* c_p1_o
        const complex_t* c_p2_o
        mirror_connections conn = <mirror_connections> ws.mc.conn_ptrs

        frequency_info_t freq
        int i

    for i in range(ws.sim.num_frequencies):
        freq = ws.sim.frequency_info[i]
        phase_shift = 2.0 * phi * (1 + freq.f / f0)
        _tuning = cexp(1.0j * phase_shift)
        _ctuning = conj(_tuning)

        # Reflections
        (<SubCCSView>conn.P1i_P1o[freq.index]).fill_za_zm_2(
            _r * _tuning, ws.K11.ptr, ws.K11.stride1, ws.K11.stride2
        )
        (<SubCCSView>conn.P2i_P2o[freq.index]).fill_za_zm_2(
            _r * _ctuning, ws.K22.ptr, ws.K22.stride1, ws.K22.stride2
        )
        # Transmission
        (<SubCCSView>conn.P1i_P2o[freq.index]).fill_za_zm_2(
            _it, ws.K12.ptr, ws.K12.stride1, ws.K12.stride2
        )
        (<SubCCSView>conn.P2i_P1o[freq.index]).fill_za_zm_2(
            _it, ws.K21.ptr, ws.K21.stride1, ws.K21.stride2
        )

        if ws.sim.is_audio:
            c_p1_o = &ws.sim.DC.out_view[ws.sim.field_fast_2(
                ws.car_p1o_rhs_idx,
                ws.car_p_num_hom,
                freq.audio_carrier_index,
                0
            )]

            c_p2_o = &ws.sim.DC.out_view[ws.sim.field_fast_2(
                ws.car_p2o_rhs_idx,
                ws.car_p_num_hom,
                freq.audio_carrier_index,
                0
            )]

        #     # -------------------------------------------------
        #     # Optical to mechanical connections
        #     # -------------------------------------------------
        #     # - Longitudinal
        #     # -------------------------------------------------
        #     field_to_long = free_mass_tf(freq.f - freq.f_car) / (mass * C_LIGHT * x_scale)

        #     with sim.component_edge_fill(
        #         mirror, 'p1.i->mech.z', freq, None
        #     ) as mat:
        #         if is_lower_sb:
        #             np.multiply(-1 * field_to_long, c_p1_i.T, out=mat[:])
        #         else:
        #             np.multiply(-1 * field_to_long, c_p1_i.conj().T, out=mat[:])

        #     with sim.component_edge_fill(
        #         mirror, 'p1.o->mech.z', freq, None
        #     ) as mat:
        #         if is_lower_sb:
        #             np.multiply(-1 * field_to_long, c_p1_o.T, out=mat[:])
        #         else:
        #             np.multiply(-1 * field_to_long, c_p1_o.conj().T, out=mat[:])

        #     with sim.component_edge_fill(
        #         mirror, 'p2.i->mech.z', freq, None
        #     ) as mat:
        #         if is_lower_sb:
        #             np.multiply(field_to_long, c_p2_i.T, out=mat[:])
        #         else:
        #             np.multiply(field_to_long, c_p2_i.conj().T, out=mat[:])

        #     with sim.component_edge_fill(
        #         mirror, 'p2.o->mech.z', freq, None
        #     ) as mat:
        #         if is_lower_sb:
        #             np.multiply(field_to_long, c_p2_o.T, out=mat[:])
        #         else:
        #             np.multiply(field_to_long, c_p2_o.conj().T, out=mat[:])

            # -----------------------------------------------------------------
            # Mechanical to optical connections
            # -----------------------------------------------------------------
            # - Longitudinal
            # -----------------------------------------------------------------
            # As the output has a mixture of both refl and transmitted we only
            # modulate the incoming and refl'd field so we have to propagate
            # the input

            # Detuning phase is the phase the carrier picks up from reference point
            # to the mirror surface, then scattered into a different frequency and
            # propagated back to the reference point from the mirror surface.
            #
            # phase_shift = phi * (1 + car.f / f0) + phi * (1 + freq.f/f0)
            #             = phi * (2 + (order*fsig + freq.f) / f0)
            phase_shift = phi * (2 + (freq.f + freq.f_car)/f0)

            # -----------------------------------------------------------------
            # Signal generation z->p1.o
            _tuning = cexp(1.0j * phase_shift)
            # Get incoming carrier field amplitudes
            c_p1_i = &ws.sim.DC.out_view[ws.sim.field_fast_2(
                ws.car_p1i_rhs_idx,
                ws.car_p_num_hom,
                freq.audio_carrier_index,
                0
            )]
            (<SubCCSView>conn.Z_P1o[freq.index]).fill_za_zmv (
                long_to_field*_tuning,
                ws.K11.ptr, ws.K11.stride1, ws.K11.stride2,
                c_p1_i, 1 # 1D contiguous array from outview
            )
            # -----------------------------------------------------------------
            # Signal generation z->p2.o
            # extra 180 phase here as we're doing the opposite
            # modulation when looked at from the other side of the mirror
            _ctuning = conj(_tuning)
            c_p2_i = &ws.sim.DC.out_view[ws.sim.field_fast_2(
                ws.car_p2i_rhs_idx,
                ws.car_p_num_hom,
                freq.audio_carrier_index,
                0
            )]
            (<SubCCSView>conn.Z_P2o[freq.index]).fill_za_zmv (
                -long_to_field*_ctuning,
                ws.K22.ptr, ws.K22.stride1, ws.K22.stride2,
                c_p2_i, 1 # 1D contiguous array from outview
            )

beamsplitter_fill = FillFuncWrapper.make_from_ptr(c_beamsplitter_fill)
cdef object c_beamsplitter_fill(ConnectorWorkspace cws):
    r"""
    Fills the sub-matrix of the interferometer matrix held by `sim`, corresponding
    to the `beamsplitter` component.

    A beam splitter is similar to a mirror except for the extra parameter :math:`\alpha`,
    which indicates the angle of incidence of the incoming beams, and that it has four
    ports with two couplings each. This is shown in :numref:`fig_bs_couplings`. See
    :func:`mirror_fill` for details on the common surface arguments.

    .. _fig_bs_couplings:
    .. figure:: ../images/beamsplitter.*
        :align: center

        Field couplings at a beam splitter with a representation of the reference plane and
        the angle of incidence.

    Displacement of the beam splitter is assumed to be perpendicular to its optical surface,
    therefore the angle of incidence affects the phase change of the reflected light. This phase
    shift is given by,

    .. math::
        \varphi = 2\phi\frac{\omega}{\omega_0} \cos{\left(\alpha\right)},

    where :math:`omega` is the angular frequency of the reflected light.

    From this (and the details given in :func:`mirror_fill`), for each frequency light field :math:`f`
    in the interferometer, the following quantities are computed in general (including higher-order
    spatial modes) for the field couplings,

    .. math::
        \begin{array}{l}
            \mathrm{bs}_{12} = r K_{12} \exp{\left(i 2\phi \left(1 + \frac{f}{f_0}\right) \cos{\alpha} \right)},\\
            \mathrm{bs}_{21} = r K_{21} \exp{\left(i 2\phi \left(1 + \frac{f}{f_0}\right) \cos{\alpha} \right)},\\
            \mathrm{bs}_{13} = it K_{13},\\
            \mathrm{bs}_{31} = it K_{31},\\
            \mathrm{bs}_{34} = r K_{34} \exp{\left(-i 2\phi \left(1 + \frac{f}{f_0}\right) \cos{\alpha} \right)},\\
            \mathrm{bs}_{43} = r K_{43} \exp{\left(-i 2\phi \left(1 + \frac{f}{f_0}\right) \cos{\alpha} \right)},\\
            \mathrm{bs}_{24} = it K_{24},\\
            \mathrm{bs}_{42} = it K_{42},
        \end{array}

    where :math:`K_{\mathrm{ij}}` are the scattering matrices for each direction (see
    :ref:`scatter_matrices`). Here, each :math:`\mathrm{bs}_{\mathrm{ij}}` term now represents a
    vector of the couplings of all higher-order spatial mode fields present.

    Parameters
    ----------
    beamsplitter : :class:`finesse.components.beamsplitter.Beamsplitter`
        The beamsplitter object to fill.

    sim : :class:`finesse.simulations.base.BaseSimulation`
        A handle to the simulation.

    values : dict
        Dictionary of evaluated model parameters.

    cos_alpha : float
        Cosine of the angle of incidence at the front surface.

    cos_alpha_2 : float
        Cosine of the angle of incidence at the back surface.

    lambda0 : float
        Wavelength of the laser beam light for the model.
    """
    cdef:
        BeamsplitterWorkspace ws = <BeamsplitterWorkspace>cws
        double f0 = C_LIGHT / ws.sim.model_data.lambda0
        double k0 = 2 * PI / ws.sim.model_data.lambda0

        complex_t _it = 1.0j * sqrt(ws.bv.T)
        double _r = sqrt(ws.bv.R)

        double phi = Math.radians(ws.bv.phi)
        double phase_shift

        complex_t _tuning
        complex_t _ctuning

        double fval # current value of the frequency object
        double f_car # current value of the frequency object's carrier
        double x_scale = ws.sim.model_data.x_scale # scaling for optical signals to motion

        # scaling factors for longitudinal motion
        # TODO (phil): should this k be carrier-specific?
        complex_t long_to_field = 1j * k0 * _r * x_scale
        complex_t field_to_long

        BaseSimulation carrier
        Py_ssize_t _i
        const complex_t *c_p1_i
        const complex_t *c_p2_i
        const complex_t *c_p3_i
        const complex_t *c_p4_i
        const complex_t *c_p1_o
        const complex_t *c_p2_o
        const complex_t *c_p3_o
        const complex_t *c_p4_o

        bint is_lower_sb
        frequency_info_t freq

    ws.cos_alpha = cos(DEG2RAD*ws.bv.alpha)
    ws.cos_alpha_2 = cos(asin(ws.nr1 / ws.nr2 * sin(DEG2RAD * ws.bv.alpha)))

    for i in range(ws.sim.num_frequencies):
        freq = ws.sim.frequency_info[i]
        phase_shift = 2.0 * phi * (1 + freq.f / f0)

        _tuning = cexp(1.0j * phase_shift * ws.cos_alpha)
        _ctuning = cexp(-1.0j * phase_shift * ws.cos_alpha_2)

        (<SubCCSView>ws.bc.P1i_P2o.views[freq.index]).fill_za_zm_2(_r * _tuning, ws.K12.ptr, ws.K12.stride1, ws.K12.stride2)
        (<SubCCSView>ws.bc.P2i_P1o.views[freq.index]).fill_za_zm_2(_r * _tuning, ws.K21.ptr, ws.K21.stride1, ws.K21.stride2)

        (<SubCCSView>ws.bc.P3i_P4o.views[freq.index]).fill_za_zm_2(_r * _ctuning, ws.K34.ptr, ws.K34.stride1, ws.K34.stride2)
        (<SubCCSView>ws.bc.P4i_P3o.views[freq.index]).fill_za_zm_2(_r * _ctuning, ws.K43.ptr, ws.K43.stride1, ws.K43.stride2)

        (<SubCCSView>ws.bc.P1i_P3o.views[freq.index]).fill_za_zm_2(_it, ws.K13.ptr, ws.K13.stride1, ws.K13.stride2)
        (<SubCCSView>ws.bc.P3i_P1o.views[freq.index]).fill_za_zm_2(_it, ws.K31.ptr, ws.K31.stride1, ws.K31.stride2)

        (<SubCCSView>ws.bc.P2i_P4o.views[freq.index]).fill_za_zm_2(_it, ws.K24.ptr, ws.K24.stride1, ws.K24.stride2)
        (<SubCCSView>ws.bc.P4i_P2o.views[freq.index]).fill_za_zm_2(_it, ws.K42.ptr, ws.K42.stride1, ws.K42.stride2)

        if ws.sim.is_audio:
        #     carrier = sim.DC
        #     f_car = <double>carrier.frequencies[freq.audio_carrier_index].f

        #     with sim.component_edge_fill(
        #         beamsplitter, "phase_sig.i->mech.z", None, None
        #     ) as mat:
        #         mat[:] = np.atleast_2d(signal_gain)

        #     # Carrier field amplitudes
        #     _i = carrier.field(beamsplitter.p1.i, freq.audio_carrier_index, 0)
        #     c_p1_i = np.atleast_2d(carrier.out[_i:(_i + sim.nhoms)]).T

        #     _i = carrier.field(beamsplitter.p2.i, freq.audio_carrier_index, 0)
        #     c_p2_i = np.atleast_2d(carrier.out[_i:(_i + sim.nhoms)]).T

        #     _i = carrier.field(beamsplitter.p3.i, freq.audio_carrier_index, 0)
        #     c_p3_i = np.atleast_2d(carrier.out[_i:(_i + sim.nhoms)]).T

        #     _i = carrier.field(beamsplitter.p4.i, freq.audio_carrier_index, 0)
        #     c_p4_i = np.atleast_2d(carrier.out[_i:(_i + sim.nhoms)]).T

        #     _i = carrier.field(beamsplitter.p1.o, freq.audio_carrier_index, 0)
        #     c_p1_o = np.atleast_2d(carrier.out[_i:(_i + sim.nhoms)]).T

        #     _i = carrier.field(beamsplitter.p2.o, freq.audio_carrier_index, 0)
        #     c_p2_o = np.atleast_2d(carrier.out[_i:(_i + sim.nhoms)]).T

        #     _i = carrier.field(beamsplitter.p3.o, freq.audio_carrier_index, 0)
        #     c_p3_o = np.atleast_2d(carrier.out[_i:(_i + sim.nhoms)]).T

        #     _i = carrier.field(beamsplitter.p4.o, freq.audio_carrier_index, 0)
        #     c_p4_o = np.atleast_2d(carrier.out[_i:(_i + sim.nhoms)]).T

        #     # -------------------------------------------------
        #     # Optical to mechanical connections
        #     # -------------------------------------------------
        #     # - Longitudinal
        #     # -------------------------------------------------
        #     field_to_long = free_mass_tf(fval - f_car) / (mass * C_LIGHT * x_scale)

        #     with sim.component_edge_fill(
        #         beamsplitter, 'p1.i->mech.z', freq, None
        #     ) as mat:
        #         if is_lower_sb:
        #             np.multiply(-1 * field_to_long * cos_alpha, c_p1_i.T, out=mat[:])
        #         else:
        #             np.multiply(-1 * field_to_long * cos_alpha, c_p1_i.conj().T, out=mat[:])

        #     with sim.component_edge_fill(
        #         beamsplitter, 'p1.o->mech.z', freq, None
        #     ) as mat:
        #         if is_lower_sb:
        #             np.multiply(-1 * field_to_long * cos_alpha, c_p1_o.T, out=mat[:])
        #         else:
        #             np.multiply(-1 * field_to_long * cos_alpha, c_p1_o.conj().T, out=mat[:])

        #     with sim.component_edge_fill(
        #         beamsplitter, 'p2.i->mech.z', freq, None
        #     ) as mat:
        #         if is_lower_sb:
        #             np.multiply(-1 * field_to_long * cos_alpha, c_p2_i.T, out=mat[:])
        #         else:
        #             np.multiply(-1 * field_to_long * cos_alpha, c_p2_i.conj().T, out=mat[:])

        #     with sim.component_edge_fill(
        #         beamsplitter, 'p2.o->mech.z', freq, None
        #     ) as mat:
        #         if is_lower_sb:
        #             np.multiply(-1 * field_to_long * cos_alpha, c_p2_o.T, out=mat[:])
        #         else:
        #             np.multiply(-1 * field_to_long * cos_alpha, c_p2_o.conj().T, out=mat[:])

        #     with sim.component_edge_fill(
        #         beamsplitter, 'p3.i->mech.z', freq, None
        #     ) as mat:
        #         if is_lower_sb:
        #             np.multiply(field_to_long * cos_alpha_2, c_p3_i.T, out=mat[:])
        #         else:
        #             np.multiply(field_to_long * cos_alpha_2, c_p3_i.conj().T, out=mat[:])

        #     with sim.component_edge_fill(
        #         beamsplitter, 'p3.o->mech.z', freq, None
        #     ) as mat:
        #         if is_lower_sb:
        #             np.multiply(field_to_long * cos_alpha_2, c_p3_o.T, out=mat[:])
        #         else:
        #             np.multiply(field_to_long * cos_alpha_2, c_p3_o.conj().T, out=mat[:])

        #     with sim.component_edge_fill(
        #         beamsplitter, 'p4.i->mech.z', freq, None
        #     ) as mat:
        #         if is_lower_sb:
        #             np.multiply(field_to_long * cos_alpha_2, c_p4_i.T, out=mat[:])
        #         else:
        #             np.multiply(field_to_long * cos_alpha_2, c_p4_i.conj().T, out=mat[:])

        #     with sim.component_edge_fill(
        #         beamsplitter, 'p4.o->mech.z', freq, None
        #     ) as mat:
        #         if is_lower_sb:
        #             np.multiply(field_to_long * cos_alpha_2, c_p4_o.T, out=mat[:])
        #         else:
        #             np.multiply(field_to_long * cos_alpha_2, c_p4_o.conj().T, out=mat[:])


            # -----------------------------------------------------------------
            # Mechanical to optical connections
            # -----------------------------------------------------------------
            # - Longitudinal
            # -----------------------------------------------------------------
            # As the output has a mixture of both refl and transmitted we only
            # modulate the incoming and refl'd field so we have to propagate
            # the input

            # Detuning phase is the phase the carrier picks up from reference point
            # to the mirror surface, then scattered into a different frequency and
            # propagated back to the reference point from the mirror surface.
            #
            # phase_shift = phi * (1 + car.f / f0) + phi * (1 + freq.f/f0)
            #             = phi * (2 + (order*fsig + freq.f) / f0)
            phase_shift = phi * (2 + (freq.f + freq.f_car)/f0)
            _tuning = cexp(1.0j * phase_shift * ws.cos_alpha)

            # -----------------------------------------------------------------
            # Signal generation z->p1.o
            # Get incoming carrier field amplitudes
            c_p2_i = &ws.sim.DC.out_view[ws.sim.field_fast_2(
                ws.car_p2i_rhs_idx,
                ws.car_p_num_hom,
                freq.audio_carrier_index,
                0
            )]
            (<SubCCSView>ws.bc.Z_P1o[freq.index]).fill_za_zmv (
                long_to_field*_tuning,
                ws.K21.ptr, ws.K21.stride1, ws.K21.stride2,
                c_p2_i, 1 # 1D contiguous array from outview
            )
            # -----------------------------------------------------------------
            # Signal generation z->p2.o
            # Get incoming carrier field amplitudes
            c_p1_i = &ws.sim.DC.out_view[ws.sim.field_fast_2(
                ws.car_p1i_rhs_idx,
                ws.car_p_num_hom,
                freq.audio_carrier_index,
                0
            )]
            (<SubCCSView>ws.bc.Z_P2o[freq.index]).fill_za_zmv (
                long_to_field*_tuning,
                ws.K12.ptr, ws.K12.stride1, ws.K12.stride2,
                c_p1_i, 1 # 1D contiguous array from outview
            )

            # Tuning has different cos_alpha_2 because of nr/alpha difference
            _ctuning = conj(cexp(1.0j * phase_shift * ws.cos_alpha_2))
            # -----------------------------------------------------------------
            # Signal generation z->p3.o
            # extra 180 phase here as we're doing the opposite
            # modulation when looked at from the other side of the mirror
            c_p4_i = &ws.sim.DC.out_view[ws.sim.field_fast_2(
                ws.car_p4i_rhs_idx,
                ws.car_p_num_hom,
                freq.audio_carrier_index,
                0
            )]
            (<SubCCSView>ws.bc.Z_P3o[freq.index]).fill_za_zmv (
                -long_to_field*_ctuning,
                ws.K43.ptr, ws.K43.stride1, ws.K43.stride2,
                c_p4_i, 1 # 1D contiguous array from outview
            )
            # -----------------------------------------------------------------
            # Signal generation z->p4.o
            # extra 180 phase here as we're doing the opposite
            # modulation when looked at from the other side of the mirror
            c_p3_i = &ws.sim.DC.out_view[ws.sim.field_fast_2(
                ws.car_p3i_rhs_idx,
                ws.car_p_num_hom,
                freq.audio_carrier_index,
                0
            )]
            (<SubCCSView>ws.bc.Z_P4o[freq.index]).fill_za_zmv (
                -long_to_field*_ctuning,
                ws.K34.ptr, ws.K34.stride1, ws.K34.stride2,
                c_p3_i, 1 # 1D contiguous array from outview
            )


space_fill = FillFuncWrapper.make_from_ptr(c_space_fill)
cdef object c_space_fill(ConnectorWorkspace cws):
    r"""
    Fills the sub-matrix of the interferometer matrix held by `sim`, corresponding
    to the `space` component.

    The space component propagates a light field over a length :math:`L` with index of refraction
    :math:`n_r`. The product :math:`n_rL` is, by definition in Finesse, always a multiple of the default
    laser wavelength :math:`\lambda_0`. This defines a *macroscopic length*.

    .. _fig_space_couplings:
    .. figure:: ../images/space.*
        :align: center

        Field couplings for a space.

    The propagation only affects the phase of the field (in the plane-wave picture):

    .. math::
        s_1 = s_2 = \exp{\left(-i(\omega_0 + \Delta\omega) n_rL / c\right)}
        = \exp{\left(-i\Delta\omega n_rL / c\right)},

    where :math:`\exp{\left(-i\omega_0 n_rL / c\right)} = 1` following from the definition of macroscopic lengths
    above. The quantity :math:`\Delta\omega` is the offset to the default (angular) frequency :math:`\omega`.

    In the modal picture, Gouy phases are accumulated over space components. This results in the coupling equation
    including these phase terms such that each field of a different mode order has a different phase accumulation:

    .. math::
        s_{1, \mathrm{nm}} = s_{2, \mathrm{nm}} = \exp{\left(-i(\Delta\omega n_rL / c + n\psi_x + m\psi_y)\right)},

    where :math:`n, m` are the mode indices and :math:`\psi_x, \psi_y` are the Gouy phases of the space in tangential
    and sagittal planes, respectively. Note that if the flag `zero_tem00_gouy` is false, then :math:`n \rightarrow n + 1/2`
    and :math:`m \rightarrow m + 1/2`.

    Parameters
    ----------
    """
    cdef:
        SpaceWorkspace ws = <SpaceWorkspace>cws
        space_connections conns = <space_connections>ws.sc.ptrs
        double f0 = C_LIGHT / ws.sim.model_data.lambda0
        double nr = ws.sv.nr
        double L = ws.sv.L
        double pre_factor = 2 * PI * nr * L / C_LIGHT
        double epsilon0_c = ws.sim.model_data.EPSILON0_C
        double f_car
        double fs
        double phi
        complex_t factor

        double gouy_x = ws.sv.gouy_x
        double gouy_y = ws.sv.gouy_y

        Py_ssize_t field_idx
        int n, m, i
        double ni, mi, gouy
        frequency_info_t freq

    for i in range(ws.sim.num_frequencies):
        freq = ws.sim.frequency_info[i]
        phi = pre_factor * freq.f

        for field_idx in range(ws.sim.model_data.num_HOMs):
            n = ws.sim.model_data.homs_view[field_idx][0]
            m = ws.sim.model_data.homs_view[field_idx][1]

            if ws.zero_tem00_gouy:
                ni = n
                mi = m
            else:
                ni = n + 0.5
                mi = m + 0.5

            gouy = ni * gouy_x + mi * gouy_y
            ws.couplings[field_idx] = cexp(1j * (-phi + gouy))

        # Fill diagonals with the vector
        (<SubCCSView>conns.P1i_P2o[freq.index]).fill_zd_2(ws.couplings, 1)
        (<SubCCSView>conns.P2i_P1o[freq.index]).fill_zd_2(ws.couplings, 1)

        # if sim.is_audio:
        #     carrier = sim.DC
        #     fs = sim.model.fsig.f.eval()

        #     # Carrier field amplitudes
        #     _i = carrier.field(space.p1.i, freq.audio_carrier_index, 0)
        #     c_p1_i = np.atleast_2d(carrier.out[_i:(_i + sim.nhoms)]).T

        #     _i = carrier.field(space.p2.i, freq.audio_carrier_index, 0)
        #     c_p2_i = np.atleast_2d(carrier.out[_i:(_i + sim.nhoms)]).T

        #     if freq.audio_order < 0:
        #         # Need to conjugate the carrier as we carry the conjugate of
        #         # the lower sideband everywhere.
        #         c_p1_i = c_p1_i.conj()
        #         c_p2_i = c_p2_i.conj()

        #     f_car = <double>carrier.frequencies[freq.audio_carrier_index].f

        #     factor = 0.5 * epsilon0_c * sin(nr * L * 2 * PI * fs / (2 * C_LIGHT)) * (f0 + f_car) / fs
        #     factor *= cexp(1j * (PI / 2 + nr * L * 2 * PI / C_LIGHT * (-f_car - 0.5 * freq.f)))

        #     # TODO (pjj): these seem to be the correct equations from the manual, but don't match
        #     # finesse 2 - where do the above equations come from?
        #     #factor = 0.25 * (k0 / ks) * sin(ks * nr * L)
        #     #factor *= cexp(1j * (-PI / 2 + (k0 + ks) * nr * L))

        #     with sim.component_edge_fill(space, "phase_sig.i->p1.o", None, freq) as mat:
        #         np.multiply(c_p2_i, factor, out=mat[:])
        #     with sim.component_edge_fill(space, "phase_sig.i->p2.o", None, freq) as mat:
        #         np.multiply(c_p1_i, factor, out=mat[:])


# TODO (sjr) document in similar style to other functions in this extension
def modulator_fill(object modulator, ModulatorWorkspace ws, dict values, dict cporders, unicode mod_type):
    cdef:
        double phi = Math.radians(values["phase"])
        double phi_factor = phi
        double midx = values["midx"]

        int order = modulator.order
        int N_order = 2 * order + 1
        np.ndarray[double, ndim=1] orders = np.zeros(N_order)

        Py_ssize_t i

        bint am = mod_type == "am"
        bint positive_only = modulator.positive_only

        np.ndarray[double, ndim=1] amps
        double[::1] amps_view
        BaseSimulation sim = ws.sim

    for i in range(-order, order + 1):
        if i < 0:
            orders[N_order + i] = i
        else:
            orders[i] = i

    if am: # amplitude modulation
        amps = 0.25 * midx * np.ones(N_order)
        amps_view = amps
        amps_view[0] = 1.0 - 0.5 * midx
    else: # phase modulation
        amps = np.array(jn(orders, midx))
        amps_view = amps
        phi_factor += 0.5 * PI

    phases = np.exp(1j * phi_factor * orders)

    if positive_only:
        amps_view[0] = 1.0 - 0.5 * (1.0 - amps_view[0])

        for i in range(-order, 0):
            amps_view[N_order + i] = 0.0

    factors_12 = np.multiply.outer(amps * phases, ws.K12.data)
    factors_21 = np.multiply.outer(amps * phases, ws.K21.data)

    for (f1, f2), _order in cporders.items():
        is_lower_sb = sim.is_audio and (f1.audio_order < 0)
        with sim.component_edge_fill3(ws.owner_id, ws.connections.P1i_P2o_idx, f1.index, f2.index, is_lower_sb) as mat:
            mat[:] = factors_12[_order][:]
        with sim.component_edge_fill3(ws.owner_id, ws.connections.P2i_P1o_idx, f1.index, f2.index, is_lower_sb) as mat:
            mat[:] = factors_21[_order][:]





laser_fill_rhs = FillFuncWrapper.make_from_ptr(c_laser_fill_rhs)
cdef object c_laser_fill_rhs(ConnectorWorkspace cws):
    r"""
    Fills the right hand side (RHS) vector corresponding to the light source `laser`.

    The field amplitude is set as

    .. math::
        a_{\mathrm{in}} = \sqrt{\frac{2P}{\epsilon_c}}~\exp{\left(i \varphi\right)},

    where :math:`P` is the laser power and :math:`\varphi` is the specified phase of
    the laser.

    Parameters
    ----------

    laser : :class:`finesse.components.laser.Laser`
        The laser object to fill.

    sim : :class:`finesse.simulations.base.BaseSimulation`
        A handle to the simulation.

    values : dict
        Dictionary of evaluated model parameters.

    fsrc_index : int
        Index of source frequency bin.
    """
    cdef:
        LaserWorkspace ws = <LaserWorkspace>cws
        double epsilon0_c = ws.sim.model_data.EPSILON0_C
        complex_t pc # power coefficient of mode

        # Carrier laser injection
        complex_t Ein = sqrt(2 * ws.v.P / ws.sim.model_data.EPSILON0_C) * cexp(1.0j * Math.radians(ws.v.phase))

        Py_ssize_t i
        int n, m

    if not ws.sim.is_modal:
        ws.sim.set_source_fast(
            ws.node_id, ws.fsrc_car_idx, 0, Ein,
        )
    else:
        for i in range(ws.sim.model_data.num_HOMs):
            # TODO Speed up power coeffs, it should be an array filled
            # in initilisation then just quickly multiplied here
            n = ws.sim.model_data.homs_view[i][0]
            m = ws.sim.model_data.homs_view[i][1]

            pc = ws.power_coeffs.get((n, m), 0 + 0j)

            ws.sim.set_source(
                ws.owner.p1.o, ws.fsrc_car_idx, i, Ein*pc,
            )


laser_fill_signal = FillFuncWrapper.make_from_ptr(c_laser_fill_signal)
cdef object c_laser_fill_signal(ConnectorWorkspace cws):
    cdef:
        LaserWorkspace ws = <LaserWorkspace>cws
        laser_connections conns = <laser_connections>ws.lc.ptrs
        Py_ssize_t i, j
        double factor = ws.sim.model_data.EPSILON0_C * 0.5

        complex_t phs_sig
        complex_t frq_sig

        frequency_info_t f
        complex_t* car

    for i in range(2):
        f = ws.sim.frequency_info[ws.fcar_sig_sb_idx[i]]
        # NOTE shouldn't need multiplication by corresponding power_coeff
        #      factor as this was taken into account in DC computations
        # Update this so that frequency rhs idx is store in workspace
        j = ws.sim.DC.field_fast(ws.node_id, f.audio_carrier_index, 0)
        car = <complex_t*>&(ws.sim.DC.out_view[j])

        (<SubCCSView>conns.SIGAMP_P1o[f.index]).fill_za_zm_2(factor * 0.5, car, 1, 1)
        frq_sig = cexp(ws.PIj_2 * (1 - f.audio_order)) / ws.sim.model_data.fsig
        (<SubCCSView>conns.SIGFRQ_P1o[f.index]).fill_za_zm_2(factor * frq_sig, car, 1, 1)

        phs_sig = cexp(ws.PIj_2 * f.audio_order)
        (<SubCCSView>conns.SIGPHS_P1o[f.index]).fill_za_zm_2(factor * phs_sig, car, 1, 1)


cdef class SignalGeneratorValues(BaseCValues):
    cdef public:
        double amplitude
        double phase

    def __init__(self):
        cdef ptr_tuple_2 ptr = (&self.amplitude, &self.phase)
        cdef tuple params = ("amplitude","phase")
        self.setup(params, sizeof(ptr), <double**>&ptr)


cdef class SignalGeneratorWorkspace(ConnectorWorkspace):
    cdef public:
        SignalGeneratorValues v
        Py_ssize_t rhs_idx
        double scaling

    def __init__(self, owner, sim, refill):
        super().__init__(
            owner,
            sim,
            refill,
            Connections(sim),
            SignalGeneratorValues()
        )
        self.v = <SignalGeneratorValues>self.values


siggen_fill_rhs = FillFuncWrapper.make_from_ptr(c_siggen_fill_rhs)
cdef object c_siggen_fill_rhs(ConnectorWorkspace cws):
    cdef:
        SignalGeneratorWorkspace ws = <SignalGeneratorWorkspace>cws
        complex_t A

    A = (ws.v.amplitude * ws.scaling) * cexp(1j * ws.v.phase * DEG2RAD)
    ws.sim.set_source_fast_2(ws.rhs_idx, A)



# cdef complex_t free_mass_tf(double f) nogil:
#     cdef:
#         double PI2 = 2 * PI
#         complex_t num = 1 + 0j
#         double denom = -1 * (PI2 * f) * (PI2 * f)

#     return num / denom


# cdef complex_t transfer_func(double gain, double phase, const complex_t[::1] poles,
#         const complex_t[::1] zeros, double f) nogil:
#     cdef:
#         double PI2 = 2 * PI
#         complex_t s = 1j * PI2 * f
#         complex_t num = gain * cexp(1j * phase)
#         complex_t denom = 1
#         Py_ssize_t Nz = zeros.shape[0]
#         Py_ssize_t Np = poles.shape[0]
#         Py_ssize_t i

#     for i in range(Nz):
#         num *= s - zeros[i]
#     for i in range(Np):
#         denom *= s - poles[i]
#     return num / denom
