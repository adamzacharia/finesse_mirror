#cython: profile=True, boundscheck=False, wraparound=False, initializedcheck=False

from finesse.cymath cimport complex_t
from finesse.frequency cimport frequency_info_t
from finesse.simulations.base cimport NodeBeamParam
from finesse.cmatrix cimport SubCCSView, SubCCSView1DArray, SubCCSView2DArray
from finesse.components.workspace cimport FillFuncWrapper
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

from cpython.ref cimport PyObject

import logging

ctypedef (double*, ) ptr_tuple_1


LOGGER = logging.getLogger(__name__)

# TODO (sjr) make c_isolator_fill function?

cdef class IsolatorValues(BaseCValues):
    def __init__(IsolatorValues self):
        cdef ptr_tuple_1 ptr = (&self.S, )
        cdef tuple params = ("S", )
        self.setup(params, sizeof(ptr), <double**>&ptr)


cdef class IsolatorConnections:
    def __cinit__(self, MatrixSystemSolver mtx):
        size = mtx.optical_frequencies.size
        self.P1i_P2o = SubCCSView1DArray(size)
        self.P2i_P1o = SubCCSView1DArray(size)

        self.conn_ptrs.P1i_P2o = <PyObject**>self.P1i_P2o.views
        self.conn_ptrs.P2i_P1o = <PyObject**>self.P2i_P1o.views


cdef class IsolatorNoiseSources:
    def __cinit__(self, MatrixSystemSolver mtx):
        cdef:
            int Nfo =  mtx.optical_frequencies.size

        self.P1i = SubCCSView2DArray(Nfo, Nfo)
        self.P2i = SubCCSView2DArray(Nfo, Nfo)
        self.ptrs.P1i = <PyObject***>self.P1i.views
        self.ptrs.P2i = <PyObject***>self.P2i.views


cdef class IsolatorWorkspace(KnmConnectorWorkspace):
    def __init__(self, owner, CarrierSignalMatrixSimulation sim, bint refill):
        self.str_couplings = ("12", "21")

        super().__init__(
            owner,
            sim,
            refill,
            refill,
            IsolatorConnections(sim.carrier),
            IsolatorConnections(sim.signal),
            IsolatorValues(),
            IsolatorNoiseSources(sim.signal) if sim.signal else None
        )
        self.P1i_id = sim.carrier.node_id(owner.p1.i)
        self.P1o_id = sim.carrier.node_id(owner.p1.o)
        self.P2i_id = sim.carrier.node_id(owner.p2.i)
        self.P2o_id = sim.carrier.node_id(owner.p2.o)

    cdef void initialise_knm_workspaces(self) nogil:
        cdef:
            NodeBeamParam q_p1i = self.sim.trace[self.P1i_id]
            NodeBeamParam q_p1o = self.sim.trace[self.P1o_id]
            NodeBeamParam q_p2i = self.sim.trace[self.P2i_id]
            NodeBeamParam q_p2o = self.sim.trace[self.P2o_id]

            # Beam parameters for matched propagation of inputs
            complex_t qx_p1o_matched_trns, qy_p1o_matched_trns
            complex_t qx_p2o_matched_trns, qy_p2o_matched_trns

            double lambda0 = self.sim.model_data.lambda0
            int maxtem = self.sim.model_data.maxtem

        # Transmission at port p1 -> p2
        qx_p2o_matched_trns = q_p1i.qx
        knm_ws_init(
            &self.K12_ws_x, qx_p2o_matched_trns, q_p2o.qx, 0, 0, self.nr2, lambda0, maxtem,
        )
        qy_p2o_matched_trns = q_p1i.qy
        knm_ws_init(
            &self.K12_ws_y, qy_p2o_matched_trns, q_p2o.qy, 0, 0, self.nr2, lambda0, maxtem,
        )

        # Transmission at port p2 -> p1
        qx_p1o_matched_trns = q_p2i.qx
        knm_ws_init(
            &self.K21_ws_x, qx_p1o_matched_trns, q_p1o.qx, 0, 0, self.nr1, lambda0, maxtem,
        )
        qy_p1o_matched_trns = q_p2i.qy
        knm_ws_init(
            &self.K21_ws_y, qy_p1o_matched_trns, q_p1o.qy, 0, 0, self.nr1, lambda0, maxtem,
        )

    cdef void free_knm_workspaces(self) nogil:
        knm_ws_free(&self.K12_ws_x)
        knm_ws_free(&self.K12_ws_y)
        knm_ws_free(&self.K21_ws_x)
        knm_ws_free(&self.K21_ws_y)

    cdef void flag_changing_knm_workspaces(self):
        cdef:
            NodeBeamParam q_p1i = self.sim.trace[self.P1i_id]
            NodeBeamParam q_p2i = self.sim.trace[self.P2i_id]

            bint is_changing = q_p1i.is_changing or q_p2i.is_changing

        # Transmission at port p1 -> p2
        self.K12_ws_x.is_mm_changing = is_changing
        self.K12_ws_y.is_mm_changing = is_changing

        if knm_ws_is_changing(&self.K12_ws_x) or knm_ws_is_changing(&self.K12_ws_y):
            LOGGER.info("%s.K12 is changing", self.owner.name)

        # Transmission at port p2 -> p1
        self.K21_ws_x.is_mm_changing = is_changing
        self.K21_ws_y.is_mm_changing = is_changing

        if knm_ws_is_changing(&self.K21_ws_x) or knm_ws_is_changing(&self.K21_ws_y):
            LOGGER.info("%s.K21 is changing", self.owner.name)

    cdef void update_changing_knm_workspaces(self) nogil:
        cdef:
            NodeBeamParam q_p1i = self.sim.trace[self.P1i_id]
            NodeBeamParam q_p1o = self.sim.trace[self.P1o_id]
            NodeBeamParam q_p2i = self.sim.trace[self.P2i_id]
            NodeBeamParam q_p2o = self.sim.trace[self.P2o_id]

            complex_t qx_p1o_matched_trns, qy_p1o_matched_trns
            complex_t qx_p2o_matched_trns, qy_p2o_matched_trns

        if self.K12_ws_x.is_mm_changing:
            qx_p2o_matched_trns = q_p1i.qx
            knm_ws_recompute_mismatch(&self.K12_ws_x, qx_p2o_matched_trns, q_p2o.qx)

        if self.K12_ws_y.is_mm_changing:
            qy_p2o_matched_trns = q_p1i.qy
            knm_ws_recompute_mismatch(&self.K12_ws_y, qy_p2o_matched_trns, q_p2o.qy)

        if self.K21_ws_x.is_mm_changing:
            qx_p1o_matched_trns = q_p2i.qx
            knm_ws_recompute_mismatch(&self.K21_ws_x, qx_p1o_matched_trns, q_p1o.qx)

        if self.K21_ws_y.is_mm_changing:
            qy_p1o_matched_trns = q_p2i.qy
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

isolator_fill_qnoise = FillFuncWrapper.make_from_ptr(c_isolator_fill_qnoise)
cdef object c_isolator_fill_qnoise(ConnectorWorkspace cws):
    r"""
    Fills the quantum noise input matrix elements corresponding to this `isolator`.
    """
    cdef:
        IsolatorWorkspace ws = cws
        double qn
        isolator_noise_sources noises = ws.ns.ptrs
        frequency_info_t *freq

        Py_ssize_t i

    for i in range(ws.sim.signal.optical_frequencies.size):
        freq = &(ws.sim.signal.optical_frequencies.frequency_info[i])
        # Fill in empty port inputs if present
        qn = ws.sim.model_data.UNIT_VACUUM / 2 * (1 + freq.f_car[0] / ws.sim.model_data.f0)
        if noises.P1i[freq.index][freq.index]:
            (<SubCCSView>noises.P1i[freq.index][freq.index]).fill_za(qn)
        if noises.P2i[freq.index][freq.index]:
            (<SubCCSView>noises.P2i[freq.index][freq.index]).fill_za(qn)
