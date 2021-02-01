#cython: profile=True, boundscheck=False, wraparound=False, initializedcheck=False

cimport cython

cimport numpy as np
import numpy as np

from finesse.cymath cimport complex_t
from finesse.cymath.complex cimport conj, cexp
from finesse.cymath.gaussbeam cimport transform_q
from finesse.cymath.math cimport exp, sqrt, cos, sin, asin, isfinite
from finesse.cymath.math cimport radians
from finesse.knm cimport (
    KnmMatrix,
    KnmWorkspace,
    knm_ws_init,
    knm_ws_free,
    knm_ws_is_changing,
    knm_ws_recompute,
    knm_ws_recompute_misalignment,
    compute_knm_matrix_bh,
    reverse_gouy_phases,
    zero_tem00_phase,
    flip_odd_horizontal,
    knm_loss
)
from finesse.frequency cimport FrequencyContainer
from finesse.cmatrix cimport SubCCSView, SubCCSView1DArray
from finesse.symbols import Symbol
from finesse.simulations.basematrix cimport MatrixSystemSolver, CarrierSignalMatrixSimulation

from cpython.ref cimport PyObject, Py_XINCREF, Py_XDECREF
from libc.string cimport strcmp, memcpy
from libc.stdlib cimport free, calloc

import logging

ctypedef (double*, double*, double*, double*, double*, double*, double*, double*) ptr_tuple_8

cdef extern from "constants.h":
    long double PI
    double C_LIGHT
    double DEG2RAD


LOGGER = logging.getLogger(__name__)


cdef class MirrorValues(BaseCValues):
    def __init__(MirrorValues self):
        cdef ptr_tuple_8 ptr = (&self.R, &self.T, &self.L, &self.phi, &self.Rcx, &self.Rcy, &self.xbeta, &self.ybeta)
        cdef tuple params = ("R","T","L","phi","Rcx","Rcy","xbeta","ybeta")
        self.setup(params, sizeof(ptr), <double**>&ptr)


cdef class MirrorOpticalConnections:
    """Contains C accessible references to submatrices for
    optical connections for this element.
    """
    def __cinit__(self, object mirror, MatrixSystemSolver mtx):
        # Only 1D arrays of submatrices as no frequency coupling happening
        cdef int Nf = mtx.optical_frequencies.size

        self.P1i_P1o = SubCCSView1DArray(Nf)
        self.P2i_P2o = SubCCSView1DArray(Nf)
        self.P1i_P2o = SubCCSView1DArray(Nf)
        self.P2i_P1o = SubCCSView1DArray(Nf)
        self.opt_conn_ptrs.P1i_P1o = <PyObject**>self.P1i_P1o.views
        self.opt_conn_ptrs.P2i_P2o = <PyObject**>self.P2i_P2o.views
        self.opt_conn_ptrs.P1i_P2o = <PyObject**>self.P1i_P2o.views
        self.opt_conn_ptrs.P2i_P1o = <PyObject**>self.P2i_P1o.views


cdef class MirrorSignalConnections(MirrorOpticalConnections):
    """Contains C accessible references to submatrices for
    optical, electrical, and mechanical connections for this
    element.
    """
    def __cinit__(self, object mirror, MatrixSystemSolver mtx):
        cdef:
            int Nfo =  mtx.optical_frequencies.size

        Nmz = mirror.mech.z.num_frequencies # num of mechanic frequencies
        self.P1i_Fz = SubCCSView2DArray(Nfo, Nmz)
        self.P1o_Fz = SubCCSView2DArray(Nfo, Nmz)
        self.P2i_Fz = SubCCSView2DArray(Nfo, Nmz)
        self.P2o_Fz = SubCCSView2DArray(Nfo, Nmz)
        self.Z_P1o = SubCCSView2DArray(Nmz, Nfo)
        self.Z_P2o = SubCCSView2DArray(Nmz, Nfo)

        self.sig_conn_ptrs.P1i_Fz = <PyObject***>self.P1i_Fz.views
        self.sig_conn_ptrs.P2i_Fz = <PyObject***>self.P2i_Fz.views
        self.sig_conn_ptrs.P1o_Fz = <PyObject***>self.P1o_Fz.views
        self.sig_conn_ptrs.P2o_Fz = <PyObject***>self.P2o_Fz.views
        self.sig_conn_ptrs.Z_P1o = <PyObject***>self.Z_P1o.views
        self.sig_conn_ptrs.Z_P2o = <PyObject***>self.Z_P2o.views

cdef class MirrorNoiseSources:
    def __cinit__(self, MatrixSystemSolver mtx):
        cdef:
            int Nfo =  mtx.optical_frequencies.size

        self.P1i = SubCCSView2DArray(Nfo, Nfo)
        self.P1o = SubCCSView2DArray(Nfo, Nfo)
        self.P2i = SubCCSView2DArray(Nfo, Nfo)
        self.P2o = SubCCSView2DArray(Nfo, Nfo)
        self.ptrs.P1i = <PyObject***>self.P1i.views
        self.ptrs.P1o = <PyObject***>self.P1o.views
        self.ptrs.P2i = <PyObject***>self.P2i.views
        self.ptrs.P2o = <PyObject***>self.P2o.views

cdef class MirrorWorkspace(KnmConnectorWorkspace):
    def __init__(self, owner, CarrierSignalMatrixSimulation sim, refill):
        cdef FrequencyContainer fcnt
        self.str_couplings = ("11", "12", "21", "22")

        super().__init__(
            owner,
            sim,
            refill,
            refill,
            MirrorOpticalConnections(owner, sim.carrier),
            MirrorSignalConnections(owner, sim.signal) if sim.signal else None,
            MirrorValues(),
            MirrorNoiseSources(sim.signal) if sim.signal else None
        )
        self.mcc = self.carrier.connections
        if sim.signal:
            self.mcs = self.signal.connections
        else:
            self.mcs = None

        self.mv = self.values
        self.ns = self.signal.noise_sources if sim.signal else None

        # These are only use for beam tracing as far as I can tell
        # for the beam tracing, which only has optical nodes.
        self.P1i_id = sim.carrier.node_id(owner.p1.i)
        self.P1o_id = sim.carrier.node_id(owner.p1.o)
        self.P2i_id = sim.carrier.node_id(owner.p2.i)
        self.P2o_id = sim.carrier.node_id(owner.p2.o)

        if sim.signal:
            # If we have a signal simulation then we need to cache some indicies
            # for grabbing data when filling
            self.car_p1o_rhs_idx = sim.carrier.get_node_info(owner.p1.o)['rhs_index']
            self.car_p2o_rhs_idx = sim.carrier.get_node_info(owner.p2.o)['rhs_index']
            self.car_p1i_rhs_idx = sim.carrier.get_node_info(owner.p1.i)['rhs_index']
            self.car_p2i_rhs_idx = sim.carrier.get_node_info(owner.p2.i)['rhs_index']
            self.car_p_num_hom =   sim.carrier.get_node_info(owner.p1.o)['nhoms']
            # Get a reference to the mechanical node frequencies
            fcnt = sim.signal.mechanical_frequencies[owner.mech.z]
            self.z_mech_freqs = fcnt.frequency_info
            self.z_mech_freqs_size = sim.signal.mechanical_frequencies[owner.mech.z].size

        self.sym_abcd_Cs[:] = [
            NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL
        ]
        self.abcd_Cs[:] = [
            NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL
        ]

    def __dealloc__(self):
        cdef Py_ssize_t i
        for i in range(8):
            cy_expr_free(self.sym_abcd_Cs[i])

    cpdef compile_abcd_cy_exprs(self):
        cdef:
            object mirror = self.owner
            list abcd_handles = list(mirror._abcd_matrices.values())

        if self.sim.is_modal:
            self.abcd_Cs[:] = [
                <double*>&self.abcd_p1p1_x[1][0], <double*>&self.abcd_p1p1_y[1][0],
                <double*>&self.abcd_p2p2_x[1][0], <double*>&self.abcd_p2p2_y[1][0],
                <double*>&self.abcd_p1p2_x[1][0], <double*>&self.abcd_p1p2_y[1][0],
                <double*>&self.abcd_p2p1_x[1][0], <double*>&self.abcd_p2p1_y[1][0]
            ]

        cdef Py_ssize_t i
        cdef object[:, ::1] M_sym
        for i in range(8):
            M_sym = abcd_handles[i][0]

            # NOTE (sjr) Only element C of a Mirror ABCD matrix can possibly change
            if isinstance(M_sym[1][0], Symbol):
                ch_sym = M_sym[1][0].eval(keep_changing_symbols=True)
                if isinstance(ch_sym, Symbol):
                    self.sym_abcd_Cs[i] = cy_expr_new()
                    cy_expr_init(self.sym_abcd_Cs[i], ch_sym)

    @cython.boundscheck(False)
    @cython.wraparound(False)
    @cython.initializedcheck(False)
    cpdef update_parameter_values(self):
        ConnectorWorkspace.update_parameter_values(self)

        cdef Py_ssize_t i
        for i in range(8):
            if self.sym_abcd_Cs[i] != NULL and self.abcd_Cs[i] != NULL:
                self.abcd_Cs[i][0] = cy_expr_eval(self.sym_abcd_Cs[i])

    cdef void free_knm_workspaces(self) nogil:
        knm_ws_free(&self.K11_ws_x)
        knm_ws_free(&self.K11_ws_y)
        knm_ws_free(&self.K22_ws_x)
        knm_ws_free(&self.K22_ws_y)
        knm_ws_free(&self.K12_ws_x)
        knm_ws_free(&self.K12_ws_y)
        knm_ws_free(&self.K21_ws_x)
        knm_ws_free(&self.K21_ws_y)

    cdef void flag_changing_knm_workspaces(self):
        cdef:
            NodeBeamParam q_p1i = self.sim.trace[self.P1i_id]
            NodeBeamParam q_p2i = self.sim.trace[self.P2i_id]

            bint q_p1_or_p2_changing = q_p1i.is_changing or q_p2i.is_changing
            bint xbeta_changing = self.owner.xbeta.is_changing
            bint ybeta_changing = self.owner.ybeta.is_changing

        # Reflection at port p1 -> p1
        self.K11_ws_x.is_mm_changing = q_p1i.is_changing
        self.K11_ws_x.is_alignment_changing = xbeta_changing
        self.K11_ws_y.is_mm_changing = q_p1i.is_changing
        self.K11_ws_y.is_alignment_changing = ybeta_changing

        if knm_ws_is_changing(&self.K11_ws_x) or knm_ws_is_changing(&self.K11_ws_y):
            LOGGER.info("%s.K11 is changing", self.owner.name)

        # Reflection at port p2 -> p2
        self.K22_ws_x.is_mm_changing = q_p2i.is_changing
        self.K22_ws_x.is_alignment_changing = xbeta_changing
        self.K22_ws_y.is_mm_changing = q_p2i.is_changing
        self.K22_ws_y.is_alignment_changing = ybeta_changing

        if knm_ws_is_changing(&self.K22_ws_x) or knm_ws_is_changing(&self.K22_ws_y):
            LOGGER.info("%s.K22 is changing", self.owner.name)

        # Transmission at port p1 -> p2
        self.K12_ws_x.is_mm_changing = q_p1_or_p2_changing
        self.K12_ws_x.is_alignment_changing = xbeta_changing
        self.K12_ws_y.is_mm_changing = q_p1_or_p2_changing
        self.K12_ws_y.is_alignment_changing = ybeta_changing

        if knm_ws_is_changing(&self.K12_ws_x) or knm_ws_is_changing(&self.K12_ws_y):
            LOGGER.info("%s.K12 is changing", self.owner.name)

        # Transmission at port p2 -> p1
        self.K21_ws_x.is_mm_changing = q_p1_or_p2_changing
        self.K21_ws_x.is_alignment_changing = xbeta_changing
        self.K21_ws_y.is_mm_changing = q_p1_or_p2_changing
        self.K21_ws_y.is_alignment_changing = ybeta_changing

        if knm_ws_is_changing(&self.K21_ws_x) or knm_ws_is_changing(&self.K21_ws_y):
            LOGGER.info("%s.K21 is changing", self.owner.name)

    cdef void update_changing_knm_workspaces(self) nogil:
        cdef:
            NodeBeamParam q_p1i = self.sim.trace[self.P1i_id]
            NodeBeamParam q_p1o = self.sim.trace[self.P1o_id]
            NodeBeamParam q_p2i = self.sim.trace[self.P2i_id]
            NodeBeamParam q_p2o = self.sim.trace[self.P2o_id]

            complex_t qx_p1o_matched_refl, qy_p1o_matched_refl
            complex_t qx_p2o_matched_refl, qy_p2o_matched_refl
            complex_t qx_p1o_matched_trns, qy_p1o_matched_trns
            complex_t qx_p2o_matched_trns, qy_p2o_matched_trns

            double xbeta = self.mv.xbeta
            double ybeta = self.mv.ybeta

        if self.K11_ws_x.is_mm_changing:
            qx_p1o_matched_refl = transform_q(self.abcd_p1p1_x, q_p1i.qx, self.nr1, self.nr1)
            knm_ws_recompute(&self.K11_ws_x, qx_p1o_matched_refl, q_p1o.qx, xbeta)
        elif self.K11_ws_x.is_alignment_changing:
            knm_ws_recompute_misalignment(&self.K11_ws_x, xbeta)

        if self.K11_ws_y.is_mm_changing:
            qy_p1o_matched_refl = transform_q(self.abcd_p1p1_y, q_p1i.qy, self.nr1, self.nr1)
            knm_ws_recompute(&self.K11_ws_y, qy_p1o_matched_refl, q_p1o.qy, ybeta)
        elif self.K11_ws_y.is_alignment_changing:
            knm_ws_recompute_misalignment(&self.K11_ws_y, ybeta)

        if self.K22_ws_x.is_mm_changing:
            qx_p2o_matched_refl = transform_q(self.abcd_p2p2_x, q_p2i.qx, self.nr2, self.nr2)
            knm_ws_recompute(&self.K22_ws_x, qx_p2o_matched_refl, q_p2o.qx, xbeta)
        elif self.K22_ws_x.is_alignment_changing:
            knm_ws_recompute_misalignment(&self.K22_ws_x, xbeta)

        if self.K22_ws_y.is_mm_changing:
            qy_p2o_matched_refl = transform_q(self.abcd_p2p2_y, q_p2i.qy, self.nr2, self.nr2)
            knm_ws_recompute(&self.K22_ws_y, qy_p2o_matched_refl, q_p2o.qy, ybeta)
        elif self.K22_ws_y.is_alignment_changing:
            knm_ws_recompute_misalignment(&self.K22_ws_y, ybeta)

        if self.K12_ws_x.is_mm_changing:
            qx_p2o_matched_trns = transform_q(self.abcd_p1p2_x, q_p1i.qx, self.nr1, self.nr2)
            knm_ws_recompute(&self.K12_ws_x, qx_p2o_matched_trns, q_p2o.qx, xbeta)
        elif self.K12_ws_x.is_alignment_changing:
            knm_ws_recompute_misalignment(&self.K12_ws_x, xbeta)

        if self.K12_ws_y.is_mm_changing:
            qy_p2o_matched_trns = transform_q(self.abcd_p1p2_y, q_p1i.qy, self.nr1, self.nr2)
            knm_ws_recompute(&self.K12_ws_y, qy_p2o_matched_trns, q_p2o.qy, ybeta)
        elif self.K12_ws_y.is_alignment_changing:
            knm_ws_recompute_misalignment(&self.K12_ws_y, ybeta)

        if self.K21_ws_x.is_mm_changing:
            qx_p1o_matched_trns = transform_q(self.abcd_p2p1_x, q_p2i.qx, self.nr2, self.nr1)
            knm_ws_recompute(&self.K21_ws_x, qx_p1o_matched_trns, q_p1o.qx, xbeta)
        elif self.K21_ws_x.is_alignment_changing:
            knm_ws_recompute_misalignment(&self.K21_ws_x, xbeta)

        if self.K21_ws_y.is_mm_changing:
            qy_p1o_matched_trns = transform_q(self.abcd_p2p1_y, q_p2i.qy, self.nr2, self.nr1)
            knm_ws_recompute(&self.K21_ws_y, qy_p1o_matched_trns, q_p1o.qy, ybeta)
        elif self.K21_ws_y.is_alignment_changing:
            knm_ws_recompute_misalignment(&self.K21_ws_y, ybeta)


    cdef void compute_scattering_matrices(self):
        # Reflection p1 -> p1
        if knm_ws_is_changing(&self.K11_ws_x) or knm_ws_is_changing(&self.K11_ws_y):
            compute_knm_matrix_bh(&self.K11_ws_x, &self.K11_ws_y, self.sim.model_data.homs_view, self.K11.data_view)
            reverse_gouy_phases(self.K11.data_view, self.sim.model_data.homs_view, &self.K11_ws_x, &self.K11_ws_y, self.K11.data_view)

            if self.sim.model_data.zero_K00:
                zero_tem00_phase(self.K11.data_view, self.K11.data_view)

            flip_odd_horizontal(self.K11.data_view, self.sim.model_data.homs_view, self.K11.data_view)

            knm_loss(self.K11.data_view, self.K11_loss)

        # Reflection p2 -> p2
        if knm_ws_is_changing(&self.K22_ws_x) or knm_ws_is_changing(&self.K22_ws_y):
            compute_knm_matrix_bh(&self.K22_ws_x, &self.K22_ws_y, self.sim.model_data.homs_view, self.K22.data_view)
            reverse_gouy_phases(self.K22.data_view, self.sim.model_data.homs_view, &self.K22_ws_x, &self.K22_ws_y, self.K22.data_view)

            if self.sim.model_data.zero_K00:
                zero_tem00_phase(self.K22.data_view, self.K22.data_view)

            flip_odd_horizontal(self.K22.data_view, self.sim.model_data.homs_view, self.K22.data_view)

            knm_loss(self.K22.data_view, self.K22_loss)

        # Transmission p1 -> p2
        if knm_ws_is_changing(&self.K12_ws_x) or knm_ws_is_changing(&self.K12_ws_y):
            compute_knm_matrix_bh(&self.K12_ws_x, &self.K12_ws_y, self.sim.model_data.homs_view, self.K12.data_view)
            reverse_gouy_phases(self.K12.data_view, self.sim.model_data.homs_view, &self.K12_ws_x, &self.K12_ws_y, self.K12.data_view)

            if self.sim.model_data.zero_K00:
                zero_tem00_phase(self.K12.data_view, self.K12.data_view)

            knm_loss(self.K12.data_view, self.K12_loss)

        # Transmission p2 -> p1
        if knm_ws_is_changing(&self.K21_ws_x) or knm_ws_is_changing(&self.K21_ws_y):
            compute_knm_matrix_bh(&self.K21_ws_x, &self.K21_ws_y, self.sim.model_data.homs_view, self.K21.data_view)
            reverse_gouy_phases(self.K21.data_view, self.sim.model_data.homs_view, &self.K21_ws_x, &self.K21_ws_y, self.K21.data_view)

            if self.sim.model_data.zero_K00:
                zero_tem00_phase(self.K21.data_view, self.K21.data_view)

            knm_loss(self.K21.data_view, self.K21_loss)

    cdef void initialise_knm_workspaces(self) nogil:
        cdef:
            NodeBeamParam q_p1i = self.sim.trace[self.P1i_id]
            NodeBeamParam q_p1o = self.sim.trace[self.P1o_id]
            NodeBeamParam q_p2i = self.sim.trace[self.P2i_id]
            NodeBeamParam q_p2o = self.sim.trace[self.P2o_id]

            # Beam parameters for matched propagation of inputs
            complex_t qx_p1o_matched_refl, qy_p1o_matched_refl
            complex_t qx_p2o_matched_refl, qy_p2o_matched_refl
            complex_t qx_p1o_matched_trns, qy_p1o_matched_trns
            complex_t qx_p2o_matched_trns, qy_p2o_matched_trns

            double xbeta = self.mv.xbeta
            double ybeta = self.mv.ybeta

            # Geometric factors for mirror beta angles giving
            # gamma angle for each coupling
            double beta_factor_11 = 2.0
            double beta_factor_22 = 2.0
            double beta_factor_12 = -(1 - self.nr1 / self.nr2)
            double beta_factor_21 = 1 - self.nr2 / self.nr1

            double lambda0 = self.sim.model_data.lambda0
            int maxtem = self.sim.model_data.maxtem

        # Reflection at port p1 -> p1
        qx_p1o_matched_refl = transform_q(self.abcd_p1p1_x, q_p1i.qx, self.nr1, self.nr1)
        knm_ws_init(
            &self.K11_ws_x, qx_p1o_matched_refl, q_p1o.qx, xbeta, beta_factor_11, self.nr1, lambda0, maxtem,
        )
        qy_p1o_matched_refl = transform_q(self.abcd_p1p1_y, q_p1i.qy, self.nr1, self.nr1)
        knm_ws_init(
            &self.K11_ws_y, qy_p1o_matched_refl, q_p1o.qy, ybeta, beta_factor_11, self.nr1, lambda0, maxtem,
        )

        # Reflection at port p2 -> p2
        qx_p2o_matched_refl = transform_q(self.abcd_p2p2_x, q_p2i.qx, self.nr2, self.nr2)
        knm_ws_init(
            &self.K22_ws_x, qx_p2o_matched_refl, q_p2o.qx, xbeta, beta_factor_22, self.nr2, lambda0, maxtem,
        )
        qy_p2o_matched_refl = transform_q(self.abcd_p2p2_y, q_p2i.qy, self.nr2, self.nr2)
        knm_ws_init(
            &self.K22_ws_y, qy_p2o_matched_refl, q_p2o.qy, ybeta, -beta_factor_22, self.nr2, lambda0, maxtem,
        )

        # Transmission at port p1 -> p2
        qx_p2o_matched_trns = transform_q(self.abcd_p1p2_x, q_p1i.qx, self.nr1, self.nr2)
        knm_ws_init(
            &self.K12_ws_x, qx_p2o_matched_trns, q_p2o.qx, xbeta, beta_factor_12, self.nr2, lambda0, maxtem,
        )
        qy_p2o_matched_trns = transform_q(self.abcd_p1p2_y, q_p1i.qy, self.nr1, self.nr2)
        knm_ws_init(
            &self.K12_ws_y, qy_p2o_matched_trns, q_p2o.qy, ybeta, beta_factor_12, self.nr2, lambda0, maxtem,
        )

        # Transmission at port p2 -> p1
        qx_p1o_matched_trns = transform_q(self.abcd_p2p1_x, q_p2i.qx, self.nr2, self.nr1)
        knm_ws_init(
            &self.K21_ws_x, qx_p1o_matched_trns, q_p1o.qx, xbeta, -beta_factor_21, self.nr1, lambda0, maxtem,
        )
        qy_p1o_matched_trns = transform_q(self.abcd_p2p1_y, q_p2i.qy, self.nr2, self.nr1)
        knm_ws_init(
            &self.K21_ws_y, qy_p1o_matched_trns, q_p1o.qy, ybeta, beta_factor_21, self.nr1, lambda0, maxtem,
        )

cdef inline void mirror_fill_optical_2_optical(
        mirror_optical_connections *conn,
        MirrorWorkspace ws,
        frequency_info_t *freq,
        double r,
        complex_t it,
        double phi
    ):
    cdef double phase_shift = 2.0 * phi * (1 + freq.f / ws.sim.model_data.f0)
    cdef complex_t tuning = cexp(1.0j * phase_shift)
    cdef complex_t ctuning = conj(tuning)
    # Reflections
    (<SubCCSView>conn.P1i_P1o[freq.index]).fill_negative_za_zm_2(
        r * tuning, ws.K11.ptr, ws.K11.stride1, ws.K11.stride2
    )
    (<SubCCSView>conn.P2i_P2o[freq.index]).fill_negative_za_zm_2(
        r * ctuning, ws.K22.ptr, ws.K22.stride1, ws.K22.stride2
    )
    # Transmission
    (<SubCCSView>conn.P1i_P2o[freq.index]).fill_negative_za_zm_2(
        it, ws.K12.ptr, ws.K12.stride1, ws.K12.stride2
    )
    (<SubCCSView>conn.P2i_P1o[freq.index]).fill_negative_za_zm_2(
        it, ws.K21.ptr, ws.K21.stride1, ws.K21.stride2
    )

mirror_carrier_fill = FillFuncWrapper.make_from_ptr(c_mirror_carrier_fill)
cdef object c_mirror_carrier_fill(ConnectorWorkspace cws):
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
        complex_t _it = 1.0j * sqrt(ws.mv.T)
        double _r = sqrt(ws.mv.R)
        double phi = radians(ws.mv.phi)
        Py_ssize_t i, size
        mirror_optical_connections *conn = &ws.mcc.opt_conn_ptrs
        frequency_info_t *frequencies

    size = ws.sim.carrier.optical_frequencies.size
    frequencies = ws.sim.carrier.optical_frequencies.frequency_info

    for i in range(size):
        mirror_fill_optical_2_optical(conn, ws, &(frequencies[i]), _r, _it, phi)


mirror_signal_fill = FillFuncWrapper.make_from_ptr(c_mirror_signal_fill)
cdef object c_mirror_signal_fill(ConnectorWorkspace cws):
    cdef:
        MirrorWorkspace ws = <MirrorWorkspace>cws
        complex_t _it = 1.0j * sqrt(ws.mv.T)
        double _r = sqrt(ws.mv.R)
        double phi = radians(ws.mv.phi)
        Py_ssize_t i, size
        mirror_optical_connections *conn = &ws.mcs.opt_conn_ptrs
        mirror_signal_connections *sconn = &ws.mcs.sig_conn_ptrs
        frequency_info_t *freq
        frequency_info_t *frequencies

    size = ws.sim.signal.optical_frequencies.size
    frequencies = ws.sim.signal.optical_frequencies.frequency_info
    ws.z_to_field = 1j * ws.sim.model_data.k0 * _r * ws.sim.model_data.x_scale
    ws.field_to_Fz = 1 / (C_LIGHT * ws.sim.model_data.x_scale)

    for i in range(size):
        freq = &(frequencies[i])
        mirror_fill_optical_2_optical(conn, ws, freq, _r, _it, phi)

        if ws.z_mech_freqs_size == 1:
            single_z_mechanical_frequency_signal_calc(ws, sconn, freq, phi, 0, freq.audio_carrier_index)
        else:
            multiple_z_mechanical_freq_signal_calc(ws, sconn, freq, phi)


cdef void multiple_z_mechanical_freq_signal_calc (
        MirrorWorkspace ws,
        mirror_signal_connections *conn,
        frequency_info_t *freq,
        double phi
    ):
    """Computes the opto-mechanics for a mirror with multiple optical and mechanical frequencies.
    """

    cdef:
        const complex_t* c_p1_i = NULL
        const complex_t* c_p2_i = NULL
        const complex_t* c_p1_o = NULL
        const complex_t* c_p2_o = NULL
        Py_ssize_t i, j
        frequency_info_t *c
        frequency_info_t *s
        frequency_info_t *ofrequencies = ws.sim.carrier.optical_frequencies.frequency_info
        Py_ssize_t osize = ws.sim.carrier.optical_frequencies.size
        double fs, fc, fm

    for i in range(osize): # Loop over optical DC
        for j in range(ws.z_mech_freqs_size): # Loop over mechanical frequencies
            fs = freq.f
            fc = ofrequencies[i].f
            fm = ws.z_mech_freqs[j].f

            if (fc-fs == fm) or (fs-fc == fm):
                single_z_mechanical_frequency_signal_calc(
                    ws, conn, freq, phi,
                    j,
                    i
                )


cdef void single_z_mechanical_frequency_signal_calc (
        MirrorWorkspace ws,
        mirror_signal_connections *conn,
        frequency_info_t *freq,
        double phi,
        Py_ssize_t z_freq_idx,
        Py_ssize_t carrier_index
    ):
    cdef:
        complex_t _tuning, _ctuning
        const complex_t* c_p1_i = NULL
        const complex_t* c_p2_i = NULL
        const complex_t* c_p1_o = NULL
        const complex_t* c_p2_o = NULL

    # Get incoming/outgoing carrier field amplitudes
    c_p1_i = &ws.sim.carrier.out_view[ws.sim.carrier.field_fast_2(
        ws.car_p1i_rhs_idx,
        ws.car_p_num_hom,
        carrier_index,
        0
    )]
    c_p2_i = &ws.sim.carrier.out_view[ws.sim.carrier.field_fast_2(
        ws.car_p2i_rhs_idx,
        ws.car_p_num_hom,
        carrier_index,
        0
    )]
    c_p1_o = &ws.sim.carrier.out_view[ws.sim.carrier.field_fast_2(
        ws.car_p1o_rhs_idx,
        ws.car_p_num_hom,
        carrier_index,
        0
    )]
    c_p2_o = &ws.sim.carrier.out_view[ws.sim.carrier.field_fast_2(
        ws.car_p2o_rhs_idx,
        ws.car_p_num_hom,
        carrier_index,
        0
    )]

    # -------------------------------------------------
    # Optical to mechanical connections
    # -------------------------------------------------
    # - Longitudinal
    # -------------------------------------------------
    # These fill a nHOMx1 matrix to compute RP force
    # Using 0th index as this function assume there is a
    # single mechanical frequency.
    (<SubCCSView>conn.P1i_Fz[freq.index][z_freq_idx]).fill_negative_za_zmc (
        -ws.field_to_Fz,
        c_p1_i, 1, 1
    )
    (<SubCCSView>conn.P1o_Fz[freq.index][z_freq_idx]).fill_negative_za_zmc (
        -ws.field_to_Fz,
        c_p1_o, 1, 1
    )
    # Minus sign as we force the mirror in the opposite
    # direction from the other side
    (<SubCCSView>conn.P2i_Fz[freq.index][z_freq_idx]).fill_negative_za_zmc (
        ws.field_to_Fz,
        c_p2_i, 1, 1
    )
    (<SubCCSView>conn.P2o_Fz[freq.index][z_freq_idx]).fill_negative_za_zmc (
        ws.field_to_Fz,
        c_p2_o, 1, 1
    )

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
    phase_shift = phi * (2 + (freq.f + freq.f_car[0]) / ws.sim.model_data.f0)

    # -----------------------------------------------------------------
    # Signal generation z->p1.o
    _tuning = cexp(1.0j * phase_shift)
    (<SubCCSView>conn.Z_P1o[z_freq_idx][freq.index]).fill_negative_za_zmv (
        ws.z_to_field*_tuning,
        ws.K11.ptr, ws.K11.stride1, ws.K11.stride2,
        c_p1_i, 1 # 1D contiguous array from outview
    )
    # -----------------------------------------------------------------
    # Signal generation z->p2.o
    # extra 180 phase here as we're doing the opposite
    # modulation when looked at from the other side of the mirror
    _ctuning = conj(_tuning)
    (<SubCCSView>conn.Z_P2o[z_freq_idx][freq.index]).fill_negative_za_zmv (
        -ws.z_to_field*_ctuning,
        ws.K22.ptr, ws.K22.stride1, ws.K22.stride2,
        c_p2_i, 1 # 1D contiguous array from outview
    )


mirror_fill_qnoise = FillFuncWrapper.make_from_ptr(c_mirror_fill_qnoise)
cdef object c_mirror_fill_qnoise(ConnectorWorkspace cws):
    r"""
    Fills the quantum noise input matrix elements corresponding to this `mirror`.
    """
    cdef:
        MirrorWorkspace ws = cws
        double L1
        double L2
        double qn
        mirror_noise_sources noises = ws.ns.ptrs
        frequency_info_t *freq

        Py_ssize_t i, j

    for i in range(ws.sim.signal.optical_frequencies.size):
        freq = &(ws.sim.signal.optical_frequencies.frequency_info[i])
        for j in range(ws.sim.signal.nhoms):
            L1 = ws.mv.R * ws.K11_loss[j] + ws.mv.T * ws.K21_loss[j]
            L2 = ws.mv.R * ws.K22_loss[j] + ws.mv.T * ws.K12_loss[j]

        (<SubCCSView>noises.P1o[freq.index][freq.index]).fill_za(ws.mv.L / 2)
        (<SubCCSView>noises.P2o[freq.index][freq.index]).fill_za(ws.mv.L / 2)

        # Fill in empty port inputs if present
        qn = ws.sim.model_data.UNIT_VACUUM / 2 * (1 + freq.f_car[0] / ws.sim.model_data.f0)
        if noises.P1i[freq.index][freq.index]:
            (<SubCCSView>noises.P1i[freq.index][freq.index]).fill_za(qn)
        if noises.P2i[freq.index][freq.index]:
            (<SubCCSView>noises.P2i[freq.index][freq.index]).fill_za(qn)

        # TODO: Correct HOM handling
        #(<SubCCSView>noises.P1o[freq.index]).fill_negative_za_zm_2(
        #    _r * _tuning, ws.K11.ptr, ws.K11.stride1, ws.K11.stride2
        #)
            #(<SubCCSView>noises.P1o[freq.index]).ptr[j] = (L1 + ws.mv.L) / 2
            #(<SubCCSView>noises.P2o[freq.index]).ptr[j] = (L2 + ws.mv.L) / 2
