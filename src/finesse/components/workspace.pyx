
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
    pass
    # TODO ddb not entirely sure this sim reference is required
    #def __init__(self, sim):
    #    self.sim = sim

cdef class ConnectorMatrixSimulationInfo:
    def __init__(self, bint refill, object connections=None):
        self.fn_c = None
        self.fn_py = None
        self.fn_rhs_c = None
        self.fn_rhs_py = None
        self.refill = refill
        self.connections = connections or Connections()
        self.connection_settings = {}

    def set_fill_function(self, callback):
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

cdef class ConnectorWorkspace(ElementWorkspace):
    """
    This workspace represents the basic container for storing details
    for modelling Connector elements - those which form edges and nodes
    in a model.
    """
    def __init__(
        self,
        object owner,
        CarrierSignalMatrixSimulation sim,
        bint carrier_refill,
        bint signal_refill,
        object carrier_connections=None,
        object signal_connections=None,
        object values=None
    ):
        super().__init__(owner, values)
        self.sim = sim
        self.carrier = ConnectorMatrixSimulationInfo(carrier_refill, carrier_connections)
        self.signal = ConnectorMatrixSimulationInfo(signal_refill, signal_connections)

    cpdef compile_abcd_cy_exprs(self):
    # TODO ddb shouldn't this raise a not implemented error?
        pass
