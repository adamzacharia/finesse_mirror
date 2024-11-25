#cython: boundscheck=False, wraparound=False, initializedcheck=False

from finesse.cymath.cmatrix cimport SubCCSView1DArray

from cpython.ref cimport PyObject

import logging


LOGGER = logging.getLogger(__name__)

# TODO (sjr) make c_isolator_fill function?

cdef class IsolatorValues(BaseCValues):
    def __init__(IsolatorValues self, object isolator):
        cdef Py_ssize_t i
        super().__init__(isolator)

        for i, parameter in enumerate(self.params):
            # This has to be done manually as we can't reflectively get the
            # pointer to "R" using the parameter name string, i.e. there is
            # no equivalent to getattr(mirror, "R") for a pointer in C/Cython
            if self.params[i] == "S":
                self.S = self.ptr[i]
            else:
                raise ValueError(f"Unknown parameter {self.params[i]} in {isolator}")

        assert self.S is not NULL, "S must be set"

cdef class IsolatorConnections:
    def __cinit__(self, SparseSolver mtx):
        size = mtx.optical_frequencies.size
        self.P1i_P2o = SubCCSView1DArray(size)
        self.P2i_P1o = SubCCSView1DArray(size)

        self.conn_ptrs.P1i_P2o = <PyObject**>self.P1i_P2o.views
        self.conn_ptrs.P2i_P1o = <PyObject**>self.P2i_P1o.views


cdef class IsolatorWorkspace(KnmConnectorWorkspace):
    def __init__(self, owner, BaseSimulation sim):
        if sim.signal:
            signal_connections = IsolatorConnections(sim.signal)
        else:
            signal_connections = None
        super().__init__(
            owner,
            sim,
            IsolatorConnections(sim.carrier),
            signal_connections,
            IsolatorValues(owner)
        )
        self.P1i_id = sim.trace_node_index[owner.p1.i]
        self.P1o_id = sim.trace_node_index[owner.p1.o]
        self.P2i_id = sim.trace_node_index[owner.p2.i]
        self.P2o_id = sim.trace_node_index[owner.p2.o]
