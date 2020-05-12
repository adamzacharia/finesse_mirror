#cython: profile=True, boundscheck=False, wraparound=False, initializedcheck=False

from finesse.simulations.base cimport BaseSimulation
from finesse.cmatrix cimport SubCCSView1DArray

from ..matrixfill cimport ConnectorWorkspace, BaseCValues

from cpython.ref cimport PyObject

ctypedef (double*, ) ptr_tuple_1

cdef class LensValues(BaseCValues):
    def __init__(LensValues self):
        # NOTE (sjr) May need separation into fx, fy if
        #            we add support for astigmatic lenses
        cdef ptr_tuple_1 ptr = (&self.f, )
        cdef tuple params = ("f", )
        self.setup(params, sizeof(ptr), <double**>&ptr)


cdef class LensConnections:
    def __cinit__(self, BaseSimulation sim):
        self.P1i_P2o = SubCCSView1DArray(sim.num_frequencies)
        self.P2i_P1o = SubCCSView1DArray(sim.num_frequencies)

        self.conn_ptrs.P1i_P2o = <PyObject**>self.P1i_P2o.views
        self.conn_ptrs.P2i_P1o = <PyObject**>self.P2i_P1o.views


cdef class LensWorkspace(ConnectorWorkspace):
    def __init__(self, owner, sim, refill):
        super().__init__(
            owner,
            sim,
            refill,
            LensConnections(sim),
            LensValues()
        )
        self.lc = self.connections
        self.lv = self.values

# TODO (sjr) make c_lens_fill function?
