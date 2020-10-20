cimport numpy as np
import numpy as np
cimport cython

from libc.stdlib cimport free, calloc

from finesse.cymath.homs cimport in_mask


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
