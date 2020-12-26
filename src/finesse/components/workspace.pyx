from finesse.knm cimport KnmMatrix

import numpy as np
import finesse.components as components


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


class Connections:
    """This is a container object for storing the connection submatrices defined by
    a component. This is used in the default case where no optimised C class is provided."""
    def __init__(self, sim):
        self.sim = sim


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

        self.initialise_knm_matrices()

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

    cdef int initialise_knm_matrices(self) except -1:
        type_to_couplings = {
            components.Beamsplitter: ("12", "21", "34", "43", "13", "31", "24", "42"),
            components.Mirror: ("11", "12", "21", "22"),
            components.Lens: ("12", "21"),
            components.Isolator: ("12", "21"),
            components.Modulator: ("12", "21"),
        }
        couplings = type_to_couplings.get(type(self.owner))
        # Component doesn't scatter HOMs
        if couplings is None:
            return 0

        # K<nm>_loss arrays should also be allocated for Surfaces
        # -> these give scattering losses from each (n,m) -> all (n',m')
        cdef bint make_knm_losses = isinstance(self.owner, components.Surface)

        # Only allocate new memory for scattering matrices for the carrier
        # simulation...
        if not self.sim.is_audio:
            for coupling in couplings:
                setattr(
                    self,
                    f"K{coupling}",
                    KnmMatrix(self.sim.homs_view, self.owner.name, coupling)
                )

                if make_knm_losses:
                    setattr(self, f"K{coupling}_loss", np.ones(self.sim.nhoms))

        # ... audio simulation will use the carrier Knm matrices.
        else:
            DC = self.sim.DC
            DC_workspaces = list(filter(lambda x: x.owner is self.owner, DC.workspaces))
            if not DC_workspaces:
                raise RuntimeError(
                    "Bug encountered! Could not find a DC simulation workspace "
                    f"associated with component of name {self.owner.name}"
                )
            if len(DC_workspaces) > 1:
                raise RuntimeError(
                    "Bug encountered! Found multiple workspaces in the DC simulation "
                    f"associated with component of name {self.owner.name}"
                )

            DC_ws = DC_workspaces[0]

            for coupling in couplings:
                setattr(self, f"K{coupling}", getattr(DC_ws, f"K{coupling}"))
                if make_knm_losses:
                    setattr(self, f"K{coupling}_loss", getattr(DC_ws, f"K{coupling}_loss"))

        return 0

    cpdef compile_abcd_cy_exprs(self):
        pass
