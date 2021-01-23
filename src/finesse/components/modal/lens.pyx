#cython: profile=True, boundscheck=False, wraparound=False, initializedcheck=False

cimport cython

from finesse.cymath cimport complex_t
from finesse.cymath.gaussbeam cimport transform_q
from finesse.simulations.base cimport NodeBeamParam
from finesse.simulations.basematrix cimport CarrierSignalMatrixSimulation
from finesse.cmatrix cimport SubCCSView1DArray
from finesse.knm cimport (
    KnmMatrix,
    KnmWorkspace,
    knm_ws_init,
    knm_ws_free,
    knm_ws_is_changing,
    knm_ws_recompute_mismatch,
    compute_knm_matrix_bh,
    reverse_gouy_phases,
    zero_tem00_phase,
)
from finesse.symbols import Symbol

from cpython.ref cimport PyObject

import logging

ctypedef (double*, ) ptr_tuple_1


LOGGER = logging.getLogger(__name__)


cdef class LensValues(BaseCValues):
    def __init__(LensValues self):
        cdef ptr_tuple_1 ptr = (&self.f, )
        cdef tuple params = ("f", )
        self.setup(params, sizeof(ptr), <double**>&ptr)


cdef class LensConnections:
    def __cinit__(self, CarrierSignalMatrixSimulation sim):
        self.P1i_P2o = SubCCSView1DArray(sim.carrier.optical_frequencies.size)
        self.P2i_P1o = SubCCSView1DArray(sim.carrier.optical_frequencies.size)

        self.conn_ptrs.P1i_P2o = <PyObject**>self.P1i_P2o.views
        self.conn_ptrs.P2i_P1o = <PyObject**>self.P2i_P1o.views


cdef class LensWorkspace(KnmAutoConnectorWorkspace):
    def __init__(self, owner, CarrierSignalMatrixSimulation sim, refill):
        super().__init__(
            owner,
            sim,
            refill,
            refill,
            LensConnections(sim),
            None,
            LensValues()
        )
        self.lc = self.carrier.connections
        self.lv = self.values

        self.P1i_id = sim.carrier.node_id(owner.p1.i)
        self.P1o_id = sim.carrier.node_id(owner.p1.o)
        self.P2i_id = sim.carrier.node_id(owner.p2.i)
        self.P2o_id = sim.carrier.node_id(owner.p2.o)

        self.sym_abcd_Cx = NULL
        self.sym_abcd_Cy = NULL

    def __dealloc__(self):
        cy_expr_free(self.sym_abcd_Cx)
        cy_expr_free(self.sym_abcd_Cy)

    cpdef compile_abcd_cy_exprs(self):
        cdef:
            dict abcd_handles = self.owner._abcd_matrices
            tuple keyx = (self.owner.p1.i, self.owner.p2.o, "x")
            tuple keyy = (self.owner.p1.i, self.owner.p2.o, "y")
            cdef object[:, ::1] Mx_sym = abcd_handles[keyx][0]
            cdef object[:, ::1] My_sym = abcd_handles[keyy][0]

        # NOTE (sjr) Only element C of a Lens ABCD matrix can possibly change

        if isinstance(Mx_sym[1][0], Symbol):
            ch_sym = Mx_sym[1][0].eval(keep_changing_symbols=True)
            if isinstance(ch_sym, Symbol):
                self.sym_abcd_Cx = cy_expr_new()
                cy_expr_init(self.sym_abcd_Cx, ch_sym)

        if isinstance(My_sym[1][0], Symbol):
            ch_sym = My_sym[1][0].eval(keep_changing_symbols=True)
            if isinstance(ch_sym, Symbol):
                self.sym_abcd_Cy = cy_expr_new()
                cy_expr_init(self.sym_abcd_Cy, ch_sym)

    @cython.boundscheck(False)
    @cython.wraparound(False)
    @cython.initializedcheck(False)
    cpdef update_parameter_values(self):
        ConnectorWorkspace.update_parameter_values(self)

        if self.sym_abcd_Cx != NULL:
            self.abcd_x[1][0] = cy_expr_eval(self.sym_abcd_Cx)

        if self.sym_abcd_Cy != NULL:
            self.abcd_y[1][0] = cy_expr_eval(self.sym_abcd_Cy)

    # cdef void initialise_knm_workspaces(self) nogil:
    #     cdef:
    #         NodeBeamParam q_p1i = self.sim.trace[self.P1i_id]
    #         NodeBeamParam q_p1o = self.sim.trace[self.P1o_id]
    #         NodeBeamParam q_p2i = self.sim.trace[self.P2i_id]
    #         NodeBeamParam q_p2o = self.sim.trace[self.P2o_id]

    #         # Beam parameters for matched propagation of inputs
    #         complex_t qx_p1o_matched_trns, qy_p1o_matched_trns
    #         complex_t qx_p2o_matched_trns, qy_p2o_matched_trns

    #         double lambda0 = self.sim.model_data.lambda0
    #         int maxtem = self.sim.model_data.maxtem

    #     # Transmission at port p1 -> p2
    #     qx_p2o_matched_trns = transform_q(self.abcd_x, q_p1i.qx, self.nr1, self.nr2)
    #     knm_ws_init(
    #         &self.K12_ws_x, qx_p2o_matched_trns, q_p2o.qx, 0, 0, self.nr2, lambda0, maxtem,
    #     )
    #     qy_p2o_matched_trns = transform_q(self.abcd_y, q_p1i.qy, self.nr1, self.nr2)
    #     knm_ws_init(
    #         &self.K12_ws_y, qy_p2o_matched_trns, q_p2o.qy, 0, 0, self.nr2, lambda0, maxtem,
    #     )

    #     # Transmission at port p2 -> p1
    #     qx_p1o_matched_trns = transform_q(self.abcd_x, q_p2i.qx, self.nr2, self.nr1)
    #     knm_ws_init(
    #         &self.K21_ws_x, qx_p1o_matched_trns, q_p1o.qx, 0, 0, self.nr1, lambda0, maxtem,
    #     )
    #     qy_p1o_matched_trns = transform_q(self.abcd_y, q_p2i.qy, self.nr2, self.nr1)
    #     knm_ws_init(
    #         &self.K21_ws_y, qy_p1o_matched_trns, q_p1o.qy, 0, 0, self.nr1, lambda0, maxtem,
    #     )

    # cdef void free_knm_workspaces(self) nogil:
    #     knm_ws_free(&self.K12_ws_x)
    #     knm_ws_free(&self.K12_ws_y)
    #     knm_ws_free(&self.K21_ws_x)
    #     knm_ws_free(&self.K21_ws_y)

    # cdef void flag_changing_knm_workspaces(self):
    #     cdef:
    #         NodeBeamParam q_p1i = self.sim.trace[self.P1i_id]
    #         NodeBeamParam q_p2i = self.sim.trace[self.P2i_id]

    #         bint is_changing = q_p1i.is_changing or q_p2i.is_changing

    #     # Transmission at port p1 -> p2
    #     self.K12_ws_x.is_mm_changing = is_changing
    #     self.K12_ws_y.is_mm_changing = is_changing

    #     if knm_ws_is_changing(&self.K12_ws_x) or knm_ws_is_changing(&self.K12_ws_y):
    #         LOGGER.info("%s.K12 is changing", self.owner.name)

    #     # Transmission at port p2 -> p1
    #     self.K21_ws_x.is_mm_changing = is_changing
    #     self.K21_ws_y.is_mm_changing = is_changing

    #     if knm_ws_is_changing(&self.K21_ws_x) or knm_ws_is_changing(&self.K21_ws_y):
    #         LOGGER.info("%s.K21 is changing", self.owner.name)

    cdef void update_changing_knm_workspaces(self) nogil:
        cdef:
            NodeBeamParam q_p1i = self.sim.trace[self.P1i_id]
            NodeBeamParam q_p1o = self.sim.trace[self.P1o_id]
            NodeBeamParam q_p2i = self.sim.trace[self.P2i_id]
            NodeBeamParam q_p2o = self.sim.trace[self.P2o_id]

            complex_t qx_p1o_matched_trns, qy_p1o_matched_trns
            complex_t qx_p2o_matched_trns, qy_p2o_matched_trns

        if self.K12_ws_x.is_mm_changing:
            qx_p2o_matched_trns = transform_q(self.abcd_x, q_p1i.qx, self.nr1, self.nr2)
            knm_ws_recompute_mismatch(&self.K12_ws_x, qx_p2o_matched_trns, q_p2o.qx)

        if self.K12_ws_y.is_mm_changing:
            qy_p2o_matched_trns = transform_q(self.abcd_y, q_p1i.qy, self.nr1, self.nr2)
            knm_ws_recompute_mismatch(&self.K12_ws_y, qy_p2o_matched_trns, q_p2o.qy)

        if self.K21_ws_x.is_mm_changing:
            qx_p1o_matched_trns = transform_q(self.abcd_x, q_p2i.qx, self.nr2, self.nr1)
            knm_ws_recompute_mismatch(&self.K21_ws_x, qx_p1o_matched_trns, q_p1o.qx)

        if self.K21_ws_y.is_mm_changing:
            qy_p1o_matched_trns = transform_q(self.abcd_y, q_p2i.qy, self.nr2, self.nr1)
            knm_ws_recompute_mismatch(&self.K21_ws_y, qy_p1o_matched_trns, q_p1o.qy)


    cdef void compute_scattering_matrices(self):
        # Transmission p1 -> p2
        if knm_ws_is_changing(&self.K12_ws_x) or knm_ws_is_changing(&self.K12_ws_y):
            compute_knm_matrix_bh(&self.K12_ws_x, &self.K12_ws_y, self.sim.model_data.homs_view, self.K12.data_view)
            reverse_gouy_phases(self.K12.data_view, self.sim.model_data.homs_view, &self.K12_ws_x, &self.K12_ws_y, self.K12.data_view)

            if self.sim.model_data.zero_K00:
                zero_tem00_phase(self.K12.data_view, self.K12.data_view)

        # Transmission p2 -> p1
        if knm_ws_is_changing(&self.K21_ws_x) or knm_ws_is_changing(&self.K21_ws_y):
            compute_knm_matrix_bh(&self.K21_ws_x, &self.K21_ws_y, self.sim.model_data.homs_view, self.K21.data_view)
            reverse_gouy_phases(self.K21.data_view, self.sim.model_data.homs_view, &self.K21_ws_x, &self.K21_ws_y, self.K21.data_view)

            if self.sim.model_data.zero_K00:
                zero_tem00_phase(self.K21.data_view, self.K21.data_view)


# TODO (sjr) make c_lens_fill function?
