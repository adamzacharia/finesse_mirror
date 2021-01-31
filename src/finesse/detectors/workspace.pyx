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
    def __init__(self, object owner, object sim, object values=None):
        super().__init__(owner, values)
        self.sim = sim
        self.block_size = owner.dtype_size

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

    This workspace provides a `unmasked_mode_indices` C pointer (only accessible from
    other Cython code) which stores the non-masked HOM indices. This array
    will be initialised via a call to `setup_mask` - something which should be
    performed in the _get_workspace method of the relevant detector OR the
    __init__ method of the relevant detector workspace.

    If the detector mask is empty (i.e. no modes are being masked) then the
    `unmasked_mode_indices` will simply be an array from `[0, Nhoms]` where `Nhoms` is
    the total number of modes in the simulation.
    """
    def __init__(self, owner, CarrierSignalMatrixSimulation sim, values=None):
        super().__init__(owner, sim, values)

        self.unmasked_mode_indices = NULL
        self.has_mask = False

        self.setup_mask()

    def __dealloc__(self):
        if self.unmasked_mode_indices != NULL:
            free(self.unmasked_mode_indices)
            self.unmasked_mode_indices = NULL

    @cython.boundscheck(False)
    @cython.wraparound(False)
    @cython.initializedcheck(False)
    cpdef setup_mask(self):
        cdef:
            int[:, ::1] mask
            Py_ssize_t N_mask
            Py_ssize_t i
            Py_ssize_t count = 0

            int n, m

        self.has_mask = self.owner.has_mask
        if not self.has_mask: # no mask so just copy across all mode indices
            self.num_unmasked_HOMs = self.sim.model_data.num_HOMs
            self.unmasked_mode_indices = <Py_ssize_t*> calloc(self.num_unmasked_HOMs, sizeof(Py_ssize_t))
            for i in range(self.num_unmasked_HOMs):
                self.unmasked_mode_indices[i] = i
        else:
            mask = self.owner.mask
            N_mask = mask.shape[0]
            if N_mask >= self.sim.model_data.num_HOMs:
                raise RuntimeError(
                    f"Error in detector {self.owner.name}:\n"
                    f"    Length of mask array ({N_mask}) greater than or equal to "
                    f"number of modes ({self.sim.model_data.num_HOMs})"
                )

            self.num_unmasked_HOMs = self.sim.model_data.num_HOMs - N_mask
            self.unmasked_mode_indices = <Py_ssize_t*> calloc(self.num_unmasked_HOMs, sizeof(Py_ssize_t))

            for i in range(self.sim.model_data.num_HOMs):
                n = self.sim.model_data.homs_view[i][0]
                m = self.sim.model_data.homs_view[i][1]

                if not in_mask(n, m, mask):
                    if count >= self.num_unmasked_HOMs:
                        raise RuntimeError(
                            f"Error in detector {self.owner.name}:\n"
                            f"    One or more modes in the mask array do not exist in "
                            "the model."
                        )
                    self.unmasked_mode_indices[count] = i
                    count += 1

    cdef bint hom_in_modes(self, Py_ssize_t hom_idx):
        """Check whether a HOM index is in the non-masked modes of the detector."""
        if not self.has_mask:
            return True

        cdef Py_ssize_t i
        for i in range(self.num_unmasked_HOMs):
            if self.unmasked_mode_indices[i] == hom_idx:
                return True

        return False
