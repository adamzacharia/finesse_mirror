#cython: profile=True, boundscheck=False, wraparound=False, initializedcheck=False

cimport numpy as np
import numpy as np
cimport cython

from finesse.cymath cimport complex_t
from finesse.cymath.complex cimport conj, cexp
from finesse.cymath.gaussbeam cimport transform_q
from finesse.cymath.math cimport exp, sqrt, cos, sin, asin
from finesse.cymath.math cimport radians

from finesse.knm cimport (
    KnmMatrix,
    KnmWorkspace,
    knm_ws_init,
    knm_ws_init_totalrefl,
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
from finesse.cmatrix cimport SubCCSView, SubCCSView1DArray, SubCCSView2DArray
from finesse.parameter cimport Parameter, ParameterState
from finesse.symbols import Symbol

from cpython.ref cimport PyObject, Py_XINCREF, Py_XDECREF
from libc.string cimport strcmp, memcpy
from libc.stdlib cimport free, calloc

import logging

ctypedef (double*, double*, double*, double*, double*, double*, double*, double*, double*, double*, double*) ptr_tuple_11

cdef extern from "constants.h":
    long double PI
    double C_LIGHT
    double DEG2RAD


LOGGER = logging.getLogger(__name__)


cdef class BeamsplitterConnections:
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

        self.P1i_Z = SubCCSView2DArray(sim.num_frequencies, 1)
        self.P1o_Z = SubCCSView2DArray(sim.num_frequencies, 1)
        self.P2i_Z = SubCCSView2DArray(sim.num_frequencies, 1)
        self.P2o_Z = SubCCSView2DArray(sim.num_frequencies, 1)
        self.P3i_Z = SubCCSView2DArray(sim.num_frequencies, 1)
        self.P3o_Z = SubCCSView2DArray(sim.num_frequencies, 1)
        self.P4i_Z = SubCCSView2DArray(sim.num_frequencies, 1)
        self.P4o_Z = SubCCSView2DArray(sim.num_frequencies, 1)

        self.Z_P1o = SubCCSView2DArray(1, sim.num_frequencies)
        self.Z_P2o = SubCCSView2DArray(1, sim.num_frequencies)
        self.Z_P3o = SubCCSView2DArray(1, sim.num_frequencies)
        self.Z_P4o = SubCCSView2DArray(1, sim.num_frequencies)

cdef class BeamsplitterValues(BaseCValues):
    def __init__(self):
        cdef ptr_tuple_11 ptr = (&self.R, &self.T, &self.L, &self.phi, &self.Rcx, &self.Rcy, &self.xbeta, &self.ybeta, &self.mass, &self.signal_gain, &self.alpha)
        cdef tuple params = ("R","T","L","phi","Rcx","Rcy","xbeta","ybeta","mass","signal_gain","alpha")
        self.setup(params, sizeof(ptr), <double**>&ptr)

cdef class BeamsplitterWorkspace(KnmConnectorWorkspace):
    def __init__(self, owner, BaseSimulation sim, refill):
        self.str_couplings = ("12", "21", "34", "43", "13", "31", "24", "42")

        super().__init__(
            owner,
            sim,
            refill,
            BeamsplitterConnections(sim),
            BeamsplitterValues()
        )
        self.bc = self.connections
        self.bv = self.values

        self.P1i_id = sim.node_id(owner.p1.i)
        self.P1o_id = sim.node_id(owner.p1.o)
        self.P2i_id = sim.node_id(owner.p2.i)
        self.P2o_id = sim.node_id(owner.p2.o)
        self.P3i_id = sim.node_id(owner.p3.i)
        self.P3o_id = sim.node_id(owner.p3.o)
        self.P4i_id = sim.node_id(owner.p4.i)
        self.P4o_id = sim.node_id(owner.p4.o)

        if sim.DC is not None:
            self.car_p1o_rhs_idx = sim.DC.get_node_info(owner.p1.o)['rhs_index']
            self.car_p1i_rhs_idx = sim.DC.get_node_info(owner.p1.i)['rhs_index']
            self.car_p2o_rhs_idx = sim.DC.get_node_info(owner.p2.o)['rhs_index']
            self.car_p2i_rhs_idx = sim.DC.get_node_info(owner.p2.i)['rhs_index']
            self.car_p3o_rhs_idx = sim.DC.get_node_info(owner.p3.o)['rhs_index']
            self.car_p3i_rhs_idx = sim.DC.get_node_info(owner.p3.i)['rhs_index']
            self.car_p4o_rhs_idx = sim.DC.get_node_info(owner.p4.o)['rhs_index']
            self.car_p4i_rhs_idx = sim.DC.get_node_info(owner.p4.i)['rhs_index']
            self.car_p_num_hom = sim.DC.get_node_info(owner.p1.o)['nhoms']

        self.sym_abcd_elements[:] = [
            <cy_expr**> calloc(4, sizeof(cy_expr*)), <cy_expr**> calloc(4, sizeof(cy_expr*)),
            <cy_expr**> calloc(4, sizeof(cy_expr*)), <cy_expr**> calloc(4, sizeof(cy_expr*)),
            <cy_expr**> calloc(4, sizeof(cy_expr*)), <cy_expr**> calloc(4, sizeof(cy_expr*)),
            <cy_expr**> calloc(4, sizeof(cy_expr*)), <cy_expr**> calloc(4, sizeof(cy_expr*)),
            <cy_expr**> calloc(4, sizeof(cy_expr*)), <cy_expr**> calloc(4, sizeof(cy_expr*)),
            <cy_expr**> calloc(4, sizeof(cy_expr*)), <cy_expr**> calloc(4, sizeof(cy_expr*)),
            <cy_expr**> calloc(4, sizeof(cy_expr*)), <cy_expr**> calloc(4, sizeof(cy_expr*)),
            <cy_expr**> calloc(4, sizeof(cy_expr*)), <cy_expr**> calloc(4, sizeof(cy_expr*)),
        ]
        self.abcd_elements[:] = [
            NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL,
            NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL
        ]

    def __dealloc__(self):
        cdef Py_ssize_t k, i
        for k in range(16):
            if self.sym_abcd_elements[k] == NULL:
                continue

            for i in range(4):
                cy_expr_free(self.sym_abcd_elements[k][i])

            free(self.sym_abcd_elements[k])
            self.sym_abcd_elements[k] = NULL

    cpdef compile_abcd_cy_exprs(self):
        cdef:
            object beamsplitter = self.owner
            list abcd_handles = list(beamsplitter._abcd_matrices.values())

        if self.sim.is_modal:
            # Check for total reflections first
            if self.abcd_p1p2_x is None:
                self.abcd_elements[0] = NULL
                self.abcd_elements[1] = NULL
            else:
                self.abcd_elements[0] = <double*>&self.abcd_p1p2_x[0][0]
                self.abcd_elements[1] = <double*>&self.abcd_p1p2_y[0][0]
            if self.abcd_p2p1_x is None:
                self.abcd_elements[2] = NULL
                self.abcd_elements[3] = NULL
            else:
                self.abcd_elements[2] = <double*>&self.abcd_p2p1_x[0][0]
                self.abcd_elements[3] = <double*>&self.abcd_p2p1_y[0][0]
            if self.abcd_p3p4_x is None:
                self.abcd_elements[4] = NULL
                self.abcd_elements[5] = NULL
            else:
                self.abcd_elements[4] = <double*>&self.abcd_p3p4_x[0][0]
                self.abcd_elements[5] = <double*>&self.abcd_p3p4_y[0][0]
            if self.abcd_p4p3_x is None:
                self.abcd_elements[6] = NULL
                self.abcd_elements[7] = NULL
            else:
                self.abcd_elements[6] = <double*>&self.abcd_p4p3_x[0][0]
                self.abcd_elements[7] = <double*>&self.abcd_p4p3_y[0][0]

            self.abcd_elements[8:16] = [
                <double*>&self.abcd_p1p3_x[0][0], <double*>&self.abcd_p1p3_y[0][0],
                <double*>&self.abcd_p3p1_x[0][0], <double*>&self.abcd_p3p1_y[0][0],
                <double*>&self.abcd_p2p4_x[0][0], <double*>&self.abcd_p2p4_y[0][0],
                <double*>&self.abcd_p4p2_x[0][0], <double*>&self.abcd_p4p2_y[0][0],
            ]

        cdef Py_ssize_t k, i, j
        cdef object[:, ::1] M_sym
        for k in range(16):
            if abcd_handles[k][0] is None:
                continue

            M_sym = abcd_handles[k][0]
            for i in range(2):
                for j in range(2):
                    if isinstance(M_sym[i][j], Symbol):
                        ch_sym = M_sym[i][j].eval(keep_changing_symbols=True)
                        if isinstance(ch_sym, Symbol):
                            self.sym_abcd_elements[k][2 * i + j] = cy_expr_new()
                            cy_expr_init(
                                self.sym_abcd_elements[k][2 * i + j],
                                ch_sym,
                            )

    @cython.boundscheck(False)
    @cython.wraparound(False)
    @cython.initializedcheck(False)
    cpdef update_parameter_values(self):
        ConnectorWorkspace.update_parameter_values(self)

        cdef Py_ssize_t k, i
        for k in range(16):
            if self.abcd_elements[k] == NULL:
                continue

            for i in range(4):
                if self.sym_abcd_elements[k][i] != NULL:
                    self.abcd_elements[k][i] = cy_expr_eval(
                        self.sym_abcd_elements[k][i]
                    )

    cdef void initialise_knm_workspaces(self) nogil:
        cdef:
            NodeBeamParam q_p1i = self.sim.trace[self.P1i_id]
            NodeBeamParam q_p1o = self.sim.trace[self.P1o_id]
            NodeBeamParam q_p2i = self.sim.trace[self.P2i_id]
            NodeBeamParam q_p2o = self.sim.trace[self.P2o_id]
            NodeBeamParam q_p3i = self.sim.trace[self.P3i_id]
            NodeBeamParam q_p3o = self.sim.trace[self.P3o_id]
            NodeBeamParam q_p4i = self.sim.trace[self.P4i_id]
            NodeBeamParam q_p4o = self.sim.trace[self.P4o_id]

            # Beam parameters for matched propagation of inputs
            complex_t qx_p1o_matched_refl, qy_p1o_matched_refl
            complex_t qx_p2o_matched_refl, qy_p2o_matched_refl
            complex_t qx_p3o_matched_refl, qy_p3o_matched_refl
            complex_t qx_p4o_matched_refl, qy_p4o_matched_refl
            complex_t qx_p1o_matched_trns, qy_p1o_matched_trns
            complex_t qx_p2o_matched_trns, qy_p2o_matched_trns
            complex_t qx_p3o_matched_trns, qy_p3o_matched_trns
            complex_t qx_p4o_matched_trns, qy_p4o_matched_trns

            double xbeta = self.bv.xbeta
            double ybeta = self.bv.ybeta
            double cos_alpha = self.cos_alpha
            double cos_alpha_2 = self.cos_alpha_2

            # Geometric factors for beam splitter beta angles giving
            # gamma angle for each coupling
            double beta_factor_12x = 2.0
            double beta_factor_12y = 2.0 * cos_alpha
            double beta_factor_21x = beta_factor_12x
            double beta_factor_21y = beta_factor_12y
            double beta_factor_34x = beta_factor_12x
            double beta_factor_34y = -2 * cos_alpha_2
            double beta_factor_43x = beta_factor_34x
            double beta_factor_43y = beta_factor_34y
            double beta_factor_13 = -(1 - self.nr1 / self.nr2)
            double beta_factor_31 = 1 - self.nr2 / self.nr1
            double beta_factor_24 = -(1 - self.nr1 / self.nr2)
            double beta_factor_42 = 1 - self.nr2 / self.nr1

            # Flags for which direction is the "back-side" of a beam splitter
            # giving total reflection
            bint p1p2_total_refl = self.abcd_p1p2_x is None or self.abcd_p1p2_y is None
            bint p2p1_total_refl = self.abcd_p2p1_x is None or self.abcd_p2p1_y is None
            bint p3p4_total_refl = self.abcd_p3p4_x is None or self.abcd_p3p4_y is None
            bint p4p3_total_refl = self.abcd_p4p3_x is None or self.abcd_p4p3_y is None

            double lambda0 = self.sim.model_data.lambda0
            int maxtem = self.sim.model_data.maxtem

        # Reflection at port p1 -> p2
        if p1p2_total_refl:
            knm_ws_init_totalrefl(&self.K12_ws_x)
            knm_ws_init_totalrefl(&self.K12_ws_y)
        else:
            qx_p2o_matched_refl = transform_q(self.abcd_p1p2_x, q_p1i.qx, self.nr1, self.nr1)
            knm_ws_init(
                &self.K12_ws_x, qx_p2o_matched_refl, q_p2o.qx, xbeta, beta_factor_12x, self.nr1, lambda0, maxtem,
            )
            qy_p2o_matched_refl = transform_q(self.abcd_p1p2_y, q_p1i.qy, self.nr1, self.nr1)
            knm_ws_init(
                &self.K12_ws_y, qy_p2o_matched_refl, q_p2o.qy, ybeta, beta_factor_12y, self.nr1, lambda0, maxtem,
            )

        # Reflection at port p2 -> p1
        if p2p1_total_refl:
            knm_ws_init_totalrefl(&self.K21_ws_x)
            knm_ws_init_totalrefl(&self.K21_ws_y)
        else:
            qx_p1o_matched_refl = transform_q(self.abcd_p2p1_x, q_p2i.qx, self.nr1, self.nr1)
            knm_ws_init(
                &self.K21_ws_x, qx_p1o_matched_refl, q_p1o.qx, xbeta, beta_factor_21x, self.nr1, lambda0, maxtem,
            )
            qy_p1o_matched_refl = transform_q(self.abcd_p2p1_y, q_p2i.qy, self.nr1, self.nr1)
            knm_ws_init(
                &self.K21_ws_y, qy_p1o_matched_refl, q_p1o.qy, ybeta, beta_factor_21y, self.nr1, lambda0, maxtem,
            )

        # Reflection at port p3 -> p4
        if p3p4_total_refl:
            knm_ws_init_totalrefl(&self.K34_ws_x)
            knm_ws_init_totalrefl(&self.K34_ws_y)
        else:
            qx_p4o_matched_refl = transform_q(self.abcd_p3p4_x, q_p3i.qx, self.nr2, self.nr2)
            knm_ws_init(
                &self.K34_ws_x, qx_p4o_matched_refl, q_p4o.qx, xbeta, beta_factor_34x, self.nr2, lambda0, maxtem,
            )
            qy_p4o_matched_refl = transform_q(self.abcd_p3p4_y, q_p3i.qy, self.nr2, self.nr2)
            knm_ws_init(
                &self.K34_ws_y, qy_p4o_matched_refl, q_p4o.qy, ybeta, beta_factor_34y, self.nr2, lambda0, maxtem,
            )

        # Reflection at port p4 -> p3
        if p4p3_total_refl:
            knm_ws_init_totalrefl(&self.K43_ws_x)
            knm_ws_init_totalrefl(&self.K43_ws_y)
        else:
            qx_p3o_matched_refl = transform_q(self.abcd_p4p3_x, q_p4i.qx, self.nr2, self.nr2)
            knm_ws_init(
                &self.K43_ws_x, qx_p3o_matched_refl, q_p3o.qx, xbeta, beta_factor_43x, self.nr2, lambda0, maxtem,
            )
            qy_p3o_matched_refl = transform_q(self.abcd_p4p3_y, q_p4i.qy, self.nr2, self.nr2)
            knm_ws_init(
                &self.K43_ws_y, qy_p3o_matched_refl, q_p3o.qy, ybeta, beta_factor_43y, self.nr2, lambda0, maxtem,
            )

        # Transmission at port p1 -> p3
        qx_p3o_matched_trns = transform_q(self.abcd_p1p3_x, q_p1i.qx, self.nr1, self.nr2)
        knm_ws_init(
            &self.K13_ws_x, qx_p3o_matched_trns, q_p3o.qx, xbeta, beta_factor_13, self.nr2, lambda0, maxtem,
        )
        qy_p3o_matched_trns = transform_q(self.abcd_p1p3_y, q_p1i.qy, self.nr1, self.nr2)
        knm_ws_init(
            &self.K13_ws_y, qy_p3o_matched_trns, q_p3o.qy, ybeta, beta_factor_13, self.nr2, lambda0, maxtem,
        )

        # Transmission at port p3 -> p1
        qx_p1o_matched_trns = transform_q(self.abcd_p3p1_x, q_p3i.qx, self.nr2, self.nr1)
        knm_ws_init(
            &self.K31_ws_x, qx_p1o_matched_trns, q_p1o.qx, xbeta, -beta_factor_31, self.nr1, lambda0, maxtem,
        )
        qy_p1o_matched_trns = transform_q(self.abcd_p3p1_y, q_p3i.qy, self.nr2, self.nr1)
        knm_ws_init(
            &self.K31_ws_y, qy_p1o_matched_trns, q_p1o.qy, ybeta, beta_factor_31, self.nr1, lambda0, maxtem,
        )

        # Transmission at port p2 -> p4
        qx_p4o_matched_trns = transform_q(self.abcd_p2p4_x, q_p2i.qx, self.nr1, self.nr2)
        knm_ws_init(
            &self.K24_ws_x, qx_p4o_matched_trns, q_p4o.qx, xbeta, beta_factor_24, self.nr2, lambda0, maxtem,
        )
        qy_p4o_matched_trns = transform_q(self.abcd_p2p4_y, q_p2i.qy, self.nr1, self.nr2)
        knm_ws_init(
            &self.K24_ws_y, qy_p4o_matched_trns, q_p4o.qy, ybeta, beta_factor_24, self.nr2, lambda0, maxtem,
        )

        # Transmission at port p4 -> p2
        qx_p2o_matched_trns = transform_q(self.abcd_p4p2_x, q_p4i.qx, self.nr2, self.nr1)
        knm_ws_init(
            &self.K42_ws_x, qx_p2o_matched_trns, q_p2o.qx, xbeta, -beta_factor_42, self.nr1, lambda0, maxtem,
        )
        qy_p2o_matched_trns = transform_q(self.abcd_p4p2_y, q_p4i.qy, self.nr2, self.nr1)
        knm_ws_init(
            &self.K42_ws_y, qy_p2o_matched_trns, q_p2o.qy, ybeta, beta_factor_42, self.nr1, lambda0, maxtem,
        )

    cdef void free_knm_workspaces(self) nogil:
        knm_ws_free(&self.K12_ws_x)
        knm_ws_free(&self.K12_ws_y)
        knm_ws_free(&self.K21_ws_x)
        knm_ws_free(&self.K21_ws_y)
        knm_ws_free(&self.K34_ws_x)
        knm_ws_free(&self.K34_ws_y)
        knm_ws_free(&self.K43_ws_x)
        knm_ws_free(&self.K43_ws_y)
        knm_ws_free(&self.K13_ws_x)
        knm_ws_free(&self.K13_ws_y)
        knm_ws_free(&self.K31_ws_x)
        knm_ws_free(&self.K31_ws_y)
        knm_ws_free(&self.K24_ws_x)
        knm_ws_free(&self.K24_ws_y)
        knm_ws_free(&self.K42_ws_x)
        knm_ws_free(&self.K42_ws_y)

    cdef void flag_changing_knm_workspaces(self):
        cdef:
            NodeBeamParam q_p1i = self.sim.trace[self.P1i_id]
            NodeBeamParam q_p2i = self.sim.trace[self.P2i_id]
            NodeBeamParam q_p3i = self.sim.trace[self.P3i_id]
            NodeBeamParam q_p4i = self.sim.trace[self.P4i_id]

            bint q_p1_or_p2_changing = q_p1i.is_changing or q_p2i.is_changing
            bint q_p3_or_p4_changing = q_p3i.is_changing or q_p4i.is_changing
            bint q_p1_or_p3_changing = q_p1i.is_changing or q_p3i.is_changing
            bint q_p2_or_p4_changing = q_p2i.is_changing or q_p4i.is_changing

            bint xbeta_changing = self.owner.xbeta.is_changing
            bint ybeta_changing = self.owner.ybeta.is_changing

        # Reflection at port p1 -> p2
        self.K12_ws_x.is_mm_changing = q_p1_or_p2_changing
        self.K12_ws_x.is_alignment_changing = xbeta_changing
        self.K12_ws_y.is_mm_changing = q_p1_or_p2_changing
        self.K12_ws_y.is_alignment_changing = ybeta_changing

        if knm_ws_is_changing(&self.K12_ws_x) or knm_ws_is_changing(&self.K12_ws_y):
            LOGGER.info("%s.K12 is changing", self.owner.name)

        # Reflection at port p2 -> p1
        self.K21_ws_x.is_mm_changing = q_p1_or_p2_changing
        self.K21_ws_x.is_alignment_changing = xbeta_changing
        self.K21_ws_y.is_mm_changing = q_p1_or_p2_changing
        self.K21_ws_y.is_alignment_changing = ybeta_changing

        if knm_ws_is_changing(&self.K21_ws_x) or knm_ws_is_changing(&self.K21_ws_y):
            LOGGER.info("%s.K21 is changing", self.owner.name)

        # Reflection at port p3 -> p4
        self.K34_ws_x.is_mm_changing = q_p3_or_p4_changing
        self.K34_ws_x.is_alignment_changing = xbeta_changing
        self.K34_ws_y.is_mm_changing = q_p3_or_p4_changing
        self.K34_ws_y.is_alignment_changing = ybeta_changing

        if knm_ws_is_changing(&self.K34_ws_x) or knm_ws_is_changing(&self.K34_ws_y):
            LOGGER.info("%s.K34 is changing", self.owner.name)

        # Reflection at port p4 -> p3
        self.K43_ws_x.is_mm_changing = q_p3_or_p4_changing
        self.K43_ws_x.is_alignment_changing = xbeta_changing
        self.K43_ws_y.is_mm_changing = q_p3_or_p4_changing
        self.K43_ws_y.is_alignment_changing = ybeta_changing

        if knm_ws_is_changing(&self.K43_ws_x) or knm_ws_is_changing(&self.K43_ws_y):
            LOGGER.info("%s.K43 is changing", self.owner.name)

        # Transmission at port p1 -> p3
        self.K13_ws_x.is_mm_changing = q_p1_or_p3_changing
        self.K13_ws_x.is_alignment_changing = xbeta_changing
        self.K13_ws_y.is_mm_changing = q_p1_or_p3_changing
        self.K13_ws_y.is_alignment_changing = ybeta_changing

        if knm_ws_is_changing(&self.K13_ws_x) or knm_ws_is_changing(&self.K13_ws_y):
            LOGGER.info("%s.K13 is changing", self.owner.name)

        # Transmission at port p3 -> p1
        self.K31_ws_x.is_mm_changing = q_p1_or_p3_changing
        self.K31_ws_x.is_alignment_changing = xbeta_changing
        self.K31_ws_y.is_mm_changing = q_p1_or_p3_changing
        self.K31_ws_y.is_alignment_changing = ybeta_changing

        if knm_ws_is_changing(&self.K31_ws_x) or knm_ws_is_changing(&self.K31_ws_y):
            LOGGER.info("%s.K31 is changing", self.owner.name)

        # Transmission at port p2 -> p4
        self.K24_ws_x.is_mm_changing = q_p2_or_p4_changing
        self.K24_ws_x.is_alignment_changing = xbeta_changing
        self.K24_ws_y.is_mm_changing = q_p2_or_p4_changing
        self.K24_ws_y.is_alignment_changing = ybeta_changing

        if knm_ws_is_changing(&self.K24_ws_x) or knm_ws_is_changing(&self.K24_ws_y):
            LOGGER.info("%s.K24 is changing", self.owner.name)

        # Transmission at port p4 -> p2
        self.K42_ws_x.is_mm_changing = q_p2_or_p4_changing
        self.K42_ws_x.is_alignment_changing = xbeta_changing
        self.K42_ws_y.is_mm_changing = q_p2_or_p4_changing
        self.K42_ws_y.is_alignment_changing = ybeta_changing

        if knm_ws_is_changing(&self.K42_ws_x) or knm_ws_is_changing(&self.K42_ws_y):
            LOGGER.info("%s.K42 is changing", self.owner.name)

    cdef void update_changing_knm_workspaces(self) nogil:
        cdef:
            NodeBeamParam q_p1i = self.sim.trace[self.P1i_id]
            NodeBeamParam q_p1o = self.sim.trace[self.P1o_id]
            NodeBeamParam q_p2i = self.sim.trace[self.P2i_id]
            NodeBeamParam q_p2o = self.sim.trace[self.P2o_id]
            NodeBeamParam q_p3i = self.sim.trace[self.P3i_id]
            NodeBeamParam q_p3o = self.sim.trace[self.P3o_id]
            NodeBeamParam q_p4i = self.sim.trace[self.P4i_id]
            NodeBeamParam q_p4o = self.sim.trace[self.P4o_id]

            complex_t qx_p1o_matched_refl, qy_p1o_matched_refl
            complex_t qx_p2o_matched_refl, qy_p2o_matched_refl
            complex_t qx_p3o_matched_refl, qy_p3o_matched_refl
            complex_t qx_p4o_matched_refl, qy_p4o_matched_refl
            complex_t qx_p1o_matched_trns, qy_p1o_matched_trns
            complex_t qx_p2o_matched_trns, qy_p2o_matched_trns
            complex_t qx_p3o_matched_trns, qy_p3o_matched_trns
            complex_t qx_p4o_matched_trns, qy_p4o_matched_trns

            double xbeta = self.bv.xbeta
            double ybeta = self.bv.ybeta

        # Reflection at port p1 -> p2
        if not self.K12_ws_x.total_reflection:
            if self.K12_ws_x.is_mm_changing:
                qx_p2o_matched_refl = transform_q(self.abcd_p1p2_x, q_p1i.qx, self.nr1, self.nr1)
                knm_ws_recompute(&self.K12_ws_x, qx_p2o_matched_refl, q_p2o.qx, xbeta)
            elif self.K12_ws_x.is_alignment_changing:
                knm_ws_recompute_misalignment(&self.K12_ws_x, xbeta)

        if not self.K12_ws_y.total_reflection:
            if self.K12_ws_y.is_mm_changing:
                qy_p2o_matched_refl = transform_q(self.abcd_p1p2_y, q_p1i.qy, self.nr1, self.nr1)
                knm_ws_recompute(&self.K12_ws_y, qy_p2o_matched_refl, q_p2o.qy, ybeta)
            elif self.K12_ws_y.is_alignment_changing:
                knm_ws_recompute_misalignment(&self.K12_ws_y, ybeta)

        # Reflection at port p2 -> p1
        if not self.K21_ws_x.total_reflection:
            if self.K21_ws_x.is_mm_changing:
                qx_p1o_matched_refl = transform_q(self.abcd_p2p1_x, q_p2i.qx, self.nr1, self.nr1)
                knm_ws_recompute(&self.K21_ws_x, qx_p1o_matched_refl, q_p1o.qx, xbeta)
            elif self.K21_ws_x.is_alignment_changing:
                knm_ws_recompute_misalignment(&self.K21_ws_x, xbeta)

        if not self.K21_ws_y.total_reflection:
            if self.K21_ws_y.is_mm_changing:
                qy_p1o_matched_refl = transform_q(self.abcd_p2p1_y, q_p2i.qy, self.nr1, self.nr1)
                knm_ws_recompute(&self.K21_ws_y, qy_p1o_matched_refl, q_p1o.qy, ybeta)
            elif self.K21_ws_y.is_alignment_changing:
                knm_ws_recompute_misalignment(&self.K21_ws_y, ybeta)

        # Reflection at port p3 -> p4
        if not self.K34_ws_x.total_reflection:
            if self.K34_ws_x.is_mm_changing:
                qx_p4o_matched_refl = transform_q(self.abcd_p3p4_x, q_p3i.qx, self.nr2, self.nr2)
                knm_ws_recompute(&self.K34_ws_x, qx_p4o_matched_refl, q_p4o.qx, xbeta)
            elif self.K34_ws_x.is_alignment_changing:
                knm_ws_recompute_misalignment(&self.K34_ws_x, xbeta)

        if not self.K34_ws_y.total_reflection:
            if self.K34_ws_y.is_mm_changing:
                qy_p4o_matched_refl = transform_q(self.abcd_p3p4_y, q_p3i.qy, self.nr2, self.nr2)
                knm_ws_recompute(&self.K34_ws_y, qy_p4o_matched_refl, q_p4o.qy, ybeta)
            elif self.K34_ws_y.is_alignment_changing:
                knm_ws_recompute_misalignment(&self.K34_ws_y, ybeta)

        # Reflection at port p4 -> p3
        if not self.K43_ws_x.total_reflection:
            if self.K43_ws_x.is_mm_changing:
                qx_p3o_matched_refl = transform_q(self.abcd_p4p3_x, q_p4i.qx, self.nr2, self.nr2)
                knm_ws_recompute(&self.K43_ws_x, qx_p3o_matched_refl, q_p3o.qx, xbeta)
            elif self.K43_ws_x.is_alignment_changing:
                knm_ws_recompute_misalignment(&self.K43_ws_x, xbeta)

        if not self.K43_ws_y.total_reflection:
            if self.K43_ws_y.is_mm_changing:
                qy_p3o_matched_refl = transform_q(self.abcd_p4p3_y, q_p4i.qy, self.nr2, self.nr2)
                knm_ws_recompute(&self.K43_ws_y, qy_p3o_matched_refl, q_p3o.qy, ybeta)
            elif self.K43_ws_y.is_alignment_changing:
                knm_ws_recompute_misalignment(&self.K43_ws_y, ybeta)

        # Transmission at port p1 -> p3
        if self.K13_ws_x.is_mm_changing:
            qx_p3o_matched_trns = transform_q(self.abcd_p1p3_x, q_p1i.qx, self.nr1, self.nr2)
            knm_ws_recompute(&self.K13_ws_x, qx_p3o_matched_trns, q_p3o.qx, xbeta)
        elif self.K13_ws_x.is_alignment_changing:
            knm_ws_recompute_misalignment(&self.K13_ws_x, xbeta)

        if self.K13_ws_y.is_mm_changing:
            qy_p3o_matched_trns = transform_q(self.abcd_p1p3_y, q_p1i.qy, self.nr1, self.nr2)
            knm_ws_recompute(&self.K13_ws_y, qy_p3o_matched_trns, q_p3o.qy, ybeta)
        elif self.K13_ws_y.is_alignment_changing:
            knm_ws_recompute_misalignment(&self.K13_ws_y, ybeta)

        # Transmission at port p3 -> p1
        if self.K31_ws_x.is_mm_changing:
            qx_p1o_matched_trns = transform_q(self.abcd_p3p1_x, q_p3i.qx, self.nr2, self.nr1)
            knm_ws_recompute(&self.K31_ws_x, qx_p1o_matched_trns, q_p1o.qx, xbeta)
        elif self.K31_ws_x.is_alignment_changing:
            knm_ws_recompute_misalignment(&self.K31_ws_x, xbeta)

        if self.K31_ws_y.is_mm_changing:
            qy_p1o_matched_trns = transform_q(self.abcd_p3p1_y, q_p3i.qy, self.nr2, self.nr1)
            knm_ws_recompute(&self.K31_ws_y, qy_p1o_matched_trns, q_p1o.qy, ybeta)
        elif self.K31_ws_y.is_alignment_changing:
            knm_ws_recompute_misalignment(&self.K31_ws_y, ybeta)

        # Transmission at port p2 -> p4
        if self.K24_ws_x.is_mm_changing:
            qx_p4o_matched_trns = transform_q(self.abcd_p2p4_x, q_p2i.qx, self.nr1, self.nr2)
            knm_ws_recompute(&self.K24_ws_x, qx_p4o_matched_trns, q_p4o.qx, xbeta)
        elif self.K24_ws_x.is_alignment_changing:
            knm_ws_recompute_misalignment(&self.K24_ws_x, xbeta)

        if self.K24_ws_y.is_mm_changing:
            qy_p4o_matched_trns = transform_q(self.abcd_p2p4_y, q_p2i.qy, self.nr1, self.nr2)
            knm_ws_recompute(&self.K24_ws_y, qy_p4o_matched_trns, q_p4o.qy, ybeta)
        elif self.K24_ws_y.is_alignment_changing:
            knm_ws_recompute_misalignment(&self.K24_ws_y, ybeta)

        # Transmission at port p4 -> p2
        if self.K42_ws_x.is_mm_changing:
            qx_p2o_matched_trns = transform_q(self.abcd_p4p2_x, q_p4i.qx, self.nr2, self.nr1)
            knm_ws_recompute(&self.K42_ws_x, qx_p2o_matched_trns, q_p2o.qx, xbeta)
        elif self.K42_ws_x.is_alignment_changing:
            knm_ws_recompute_misalignment(&self.K42_ws_x, xbeta)

        if self.K42_ws_y.is_mm_changing:
            qy_p2o_matched_trns = transform_q(self.abcd_p4p2_y, q_p4i.qy, self.nr2, self.nr1)
            knm_ws_recompute(&self.K42_ws_y, qy_p2o_matched_trns, q_p2o.qy, ybeta)
        elif self.K42_ws_y.is_alignment_changing:
            knm_ws_recompute_misalignment(&self.K42_ws_y, ybeta)


    cdef void compute_scattering_matrices(self):
        # Reflection p1 -> p2
        if not self.K12_ws_x.total_reflection and not self.K12_ws_y.total_reflection:
            if knm_ws_is_changing(&self.K12_ws_x) or knm_ws_is_changing(&self.K12_ws_y):
                compute_knm_matrix_bh(&self.K12_ws_x, &self.K12_ws_y, self.sim.homs_view, self.K12.data_view)
                reverse_gouy_phases(self.K12.data_view, self.sim.homs_view, &self.K12_ws_x, &self.K12_ws_y, self.K12.data_view)

                if self.sim.model_data.zero_K00:
                    zero_tem00_phase(self.K12.data_view, self.K12.data_view)

                flip_odd_horizontal(self.K12.data_view, self.sim.homs_view, self.K12.data_view)

                knm_loss(self.K12.data_view, self.K12_loss)

        # Reflection p2 -> p1
        if not self.K21_ws_x.total_reflection and not self.K21_ws_y.total_reflection:
            if knm_ws_is_changing(&self.K21_ws_x) or knm_ws_is_changing(&self.K21_ws_y):
                compute_knm_matrix_bh(&self.K21_ws_x, &self.K21_ws_y, self.sim.homs_view, self.K21.data_view)
                reverse_gouy_phases(self.K21.data_view, self.sim.homs_view, &self.K21_ws_x, &self.K21_ws_y, self.K21.data_view)

                if self.sim.model_data.zero_K00:
                    zero_tem00_phase(self.K21.data_view, self.K21.data_view)

                flip_odd_horizontal(self.K21.data_view, self.sim.homs_view, self.K21.data_view)

                knm_loss(self.K21.data_view, self.K21_loss)

        # Reflection p3 -> p4
        if not self.K34_ws_x.total_reflection and not self.K34_ws_y.total_reflection:
            if knm_ws_is_changing(&self.K34_ws_x) or knm_ws_is_changing(&self.K34_ws_y):
                compute_knm_matrix_bh(&self.K34_ws_x, &self.K34_ws_y, self.sim.homs_view, self.K34.data_view)
                reverse_gouy_phases(self.K34.data_view, self.sim.homs_view, &self.K34_ws_x, &self.K34_ws_y, self.K34.data_view)

                if self.sim.model_data.zero_K00:
                    zero_tem00_phase(self.K34.data_view, self.K34.data_view)

                flip_odd_horizontal(self.K34.data_view, self.sim.homs_view, self.K34.data_view)

                knm_loss(self.K34.data_view, self.K34_loss)

        # Reflection p4 -> p3
        if not self.K43_ws_x.total_reflection and not self.K43_ws_y.total_reflection:
            if knm_ws_is_changing(&self.K43_ws_x) or knm_ws_is_changing(&self.K43_ws_y):
                compute_knm_matrix_bh(&self.K43_ws_x, &self.K43_ws_y, self.sim.homs_view, self.K43.data_view)
                reverse_gouy_phases(self.K43.data_view, self.sim.homs_view, &self.K43_ws_x, &self.K43_ws_y, self.K43.data_view)

                if self.sim.model_data.zero_K00:
                    zero_tem00_phase(self.K43.data_view, self.K43.data_view)

                flip_odd_horizontal(self.K43.data_view, self.sim.homs_view, self.K43.data_view)

                knm_loss(self.K43.data_view, self.K43_loss)

        # Transmission p1 -> p3
        if knm_ws_is_changing(&self.K13_ws_x) or knm_ws_is_changing(&self.K13_ws_y):
            compute_knm_matrix_bh(&self.K13_ws_x, &self.K13_ws_y, self.sim.homs_view, self.K13.data_view)
            reverse_gouy_phases(self.K13.data_view, self.sim.homs_view, &self.K13_ws_x, &self.K13_ws_y, self.K13.data_view)

            if self.sim.model_data.zero_K00:
                zero_tem00_phase(self.K13.data_view, self.K13.data_view)

            knm_loss(self.K13.data_view, self.K13_loss)

        # Transmission p3 -> p1
        if knm_ws_is_changing(&self.K31_ws_x) or knm_ws_is_changing(&self.K31_ws_y):
            compute_knm_matrix_bh(&self.K31_ws_x, &self.K31_ws_y, self.sim.homs_view, self.K31.data_view)
            reverse_gouy_phases(self.K31.data_view, self.sim.homs_view, &self.K31_ws_x, &self.K31_ws_y, self.K31.data_view)

            if self.sim.model_data.zero_K00:
                zero_tem00_phase(self.K31.data_view, self.K31.data_view)

            knm_loss(self.K31.data_view, self.K31_loss)

        # Transmission p2 -> p4
        if knm_ws_is_changing(&self.K24_ws_x) or knm_ws_is_changing(&self.K24_ws_y):
            compute_knm_matrix_bh(&self.K24_ws_x, &self.K24_ws_y, self.sim.homs_view, self.K24.data_view)
            reverse_gouy_phases(self.K24.data_view, self.sim.homs_view, &self.K24_ws_x, &self.K24_ws_y, self.K24.data_view)

            if self.sim.model_data.zero_K00:
                zero_tem00_phase(self.K24.data_view, self.K24.data_view)

            knm_loss(self.K24.data_view, self.K24_loss)

        # Transmission p4 -> p2
        if knm_ws_is_changing(&self.K42_ws_x) or knm_ws_is_changing(&self.K42_ws_y):
            compute_knm_matrix_bh(&self.K42_ws_x, &self.K42_ws_y, self.sim.homs_view, self.K42.data_view)
            reverse_gouy_phases(self.K42.data_view, self.sim.homs_view, &self.K42_ws_x, &self.K42_ws_y, self.K42.data_view)

            if self.sim.model_data.zero_K00:
                zero_tem00_phase(self.K42.data_view, self.K42.data_view)

            knm_loss(self.K42.data_view, self.K42_loss)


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
    beamsplitter : :class:`.Beamsplitter`
        The beamsplitter object to fill.

    sim : :class:`.BaseSimulation`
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
        double f0 = ws.sim.model_data.f0
        double k0 = ws.sim.model_data.k0

        double _r = sqrt(ws.bv.R)
        double _t = sqrt(ws.bv.T)
        complex_t _r1, _r2, _t0

        double phi = DEG2RAD * ws.bv.phi
        double alpha = DEG2RAD * ws.bv.alpha
        double phase_shift_scaling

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

    if ws.bv.alpha == 0.0:
        ws.cos_alpha = 1
        ws.cos_alpha_2 = 1
    else:
        ws.cos_alpha = cos(alpha)
        ws.cos_alpha_2 = cos(asin(ws.nr1 / ws.nr2 * sin(alpha)))

    # Phase on reflection is not equal if nr1 != nr2 and AoI != 0
    # so the usual i on transmission phase no longer works.
    # Uses N=-1, Eq.2.25 in Living Rev Relativ (2016) 19:3 DOI 10.1007/s41114-016-0002-8
    phi_r1 = 2 * phi * ws.cos_alpha * ws.nr1
    phi_r2 = -2 * phi * ws.cos_alpha_2 * ws.nr2
    phi_t = 0.5 * (phi_r1 + phi_r2) + (np.pi/2)

    for i in range(ws.sim.num_frequencies):
        freq = ws.sim.frequency_info[i]
        phase_shift_scaling = (1 + freq.f / f0)
        _r1 = _r * cexp(1j * phi_r1 * phase_shift_scaling)
        _r2 = _r * cexp(1j * phi_r2 * phase_shift_scaling)
        _t0 = _t * cexp(1j * phi_t * phase_shift_scaling)

        (<SubCCSView>ws.bc.P1i_P2o.views[freq.index]).fill_za_zm_2(_r1, ws.K12.mtx.ptr, ws.K12.mtx.stride1, ws.K12.mtx.stride2)
        (<SubCCSView>ws.bc.P2i_P1o.views[freq.index]).fill_za_zm_2(_r1, ws.K21.mtx.ptr, ws.K21.mtx.stride1, ws.K21.mtx.stride2)
        (<SubCCSView>ws.bc.P3i_P4o.views[freq.index]).fill_za_zm_2(_r2, ws.K34.mtx.ptr, ws.K34.mtx.stride1, ws.K34.mtx.stride2)
        (<SubCCSView>ws.bc.P4i_P3o.views[freq.index]).fill_za_zm_2(_r2, ws.K43.mtx.ptr, ws.K43.mtx.stride1, ws.K43.mtx.stride2)
        (<SubCCSView>ws.bc.P1i_P3o.views[freq.index]).fill_za_zm_2(_t0, ws.K13.mtx.ptr, ws.K13.mtx.stride1, ws.K13.mtx.stride2)
        (<SubCCSView>ws.bc.P3i_P1o.views[freq.index]).fill_za_zm_2(_t0, ws.K31.mtx.ptr, ws.K31.mtx.stride1, ws.K31.mtx.stride2)
        (<SubCCSView>ws.bc.P2i_P4o.views[freq.index]).fill_za_zm_2(_t0, ws.K24.mtx.ptr, ws.K24.mtx.stride1, ws.K24.mtx.stride2)
        (<SubCCSView>ws.bc.P4i_P2o.views[freq.index]).fill_za_zm_2(_t0, ws.K42.mtx.ptr, ws.K42.mtx.stride1, ws.K42.mtx.stride2)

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
            (<SubCCSView>ws.bc.Z_P1o[0, freq.index]).fill_za_zmv (
                long_to_field*_tuning,
                ws.K21.mtx.ptr, ws.K21.mtx.stride1, ws.K21.mtx.stride2,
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
            (<SubCCSView>ws.bc.Z_P2o[0, freq.index]).fill_za_zmv (
                long_to_field*_tuning,
                ws.K12.mtx.ptr, ws.K12.mtx.stride1, ws.K12.mtx.stride2,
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
            (<SubCCSView>ws.bc.Z_P3o[0, freq.index]).fill_za_zmv (
                -long_to_field*_ctuning,
                ws.K43.mtx.ptr, ws.K43.mtx.stride1, ws.K43.mtx.stride2,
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
            (<SubCCSView>ws.bc.Z_P4o[0, freq.index]).fill_za_zmv (
                -long_to_field*_ctuning,
                ws.K34.mtx.ptr, ws.K34.mtx.stride1, ws.K34.mtx.stride2,
                c_p3_i, 1 # 1D contiguous array from outview
            )
