from finesse.cymath cimport complex_t
from finesse.cymath.complex cimport conj, cexp
from finesse.cymath.math cimport exp, sqrt, cos, sin, asin, isfinite
from finesse.cymath.math cimport radians
from finesse.simulations.base cimport frequency_info_t, BaseSimulation, NodeBeamParam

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

import numpy as np
cimport numpy as np
from scipy.special import jn

import logging

cdef extern from "constants.h":
    long double PI
    double C_LIGHT
    double DEG2RAD


LOGGER = logging.getLogger(__name__)


cdef class ModulatorWorkspace(ConnectorWorkspace):
    def __init__(self, object owner, BaseSimulation sim, bint refill):
        from finesse.components.workspace import Connections
        super().__init__(owner, sim, refill, Connections(sim))

        self.P1i_id = sim.node_id(owner.p1.i)
        self.P1o_id = sim.node_id(owner.p1.o)
        self.P2i_id = sim.node_id(owner.p2.i)
        self.P2o_id = sim.node_id(owner.p2.o)


def modulator_fill(object modulator, ModulatorWorkspace ws, dict values, dict cporders, unicode
        mod_type, bint quantum_fill=False):
    cdef:
        double phi = radians(values["phase"])
        double phi_factor = phi
        double midx = values["midx"]

        int order = modulator.order
        int N_order = 2 * order + 1
        np.ndarray[double, ndim=1] orders = np.zeros(N_order)

        Py_ssize_t i

        bint am = mod_type == "am"
        bint positive_only = modulator.positive_only

        np.ndarray[double, ndim=1] amps
        double[::1] amps_view
        BaseSimulation sim = ws.sim

    for i in range(-order, order + 1):
        if i < 0:
            orders[N_order + i] = i
        else:
            orders[i] = i

    if am: # amplitude modulation
        amps = 0.25 * midx * np.ones(N_order)
        amps_view = amps
        amps_view[0] = 1.0 - 0.5 * midx
    else: # phase modulation
        amps = np.array(jn(orders, midx))
        amps_view = amps
        phi_factor += 0.5 * PI

    phases = np.exp(1j * phi_factor * orders)

    if positive_only:
        amps_view[0] = 1.0 - 0.5 * (1.0 - amps_view[0])

        for i in range(-order, 0):
            amps_view[N_order + i] = 0.0

    factors_12 = np.multiply.outer(amps * phases, ws.K12.data)
    factors_21 = np.multiply.outer(amps * phases, ws.K21.data)

    for (f1, f2), _order in cporders.items():
        if quantum_fill and f1.index != f2.index:
            with sim.component_edge_fill3(ws.owner_id, ws.connections.P1i_P2o_idx, f1.index, f2.index) as mat:
                mat[:] = 0
            with sim.component_edge_fill3(ws.owner_id, ws.connections.P2i_P1o_idx, f1.index, f2.index) as mat:
                mat[:] = 0
        else:
            with sim.component_edge_fill3(ws.owner_id, ws.connections.P1i_P2o_idx, f1.index, f2.index) as mat:
                mat[:] = factors_12[_order][:]
            with sim.component_edge_fill3(ws.owner_id, ws.connections.P2i_P1o_idx, f1.index, f2.index) as mat:
                mat[:] = factors_21[_order][:]


cdef void initialise_knm_workspaces(ModulatorWorkspace ws) nogil:
    cdef:
        NodeBeamParam q_p1i = ws.sim.trace[ws.P1i_id]
        NodeBeamParam q_p1o = ws.sim.trace[ws.P1o_id]
        NodeBeamParam q_p2i = ws.sim.trace[ws.P2i_id]
        NodeBeamParam q_p2o = ws.sim.trace[ws.P2o_id]

        # Beam parameters for matched propagation of inputs
        complex_t qx_p1o_matched_trns, qy_p1o_matched_trns
        complex_t qx_p2o_matched_trns, qy_p2o_matched_trns

        double lambda0 = ws.sim.model_data.lambda0
        int maxtem = ws.sim.model_data.maxtem

    # Transmission at port p1 -> p2
    qx_p2o_matched_trns = q_p1i.qx
    knm_ws_init(
        &ws.K12_ws_x, qx_p2o_matched_trns, q_p2o.qx, 0, 0, ws.nr2, lambda0, maxtem,
    )
    qy_p2o_matched_trns = q_p1i.qy
    knm_ws_init(
        &ws.K12_ws_y, qy_p2o_matched_trns, q_p2o.qy, 0, 0, ws.nr2, lambda0, maxtem,
    )

    # Transmission at port p2 -> p1
    qx_p1o_matched_trns = q_p2i.qx
    knm_ws_init(
        &ws.K21_ws_x, qx_p1o_matched_trns, q_p1o.qx, 0, 0, ws.nr1, lambda0, maxtem,
    )
    qy_p1o_matched_trns = q_p2i.qy
    knm_ws_init(
        &ws.K21_ws_y, qy_p1o_matched_trns, q_p1o.qy, 0, 0, ws.nr1, lambda0, maxtem,
    )

cdef void free_knm_workspaces(ModulatorWorkspace ws) nogil:
    knm_ws_free(&ws.K12_ws_x)
    knm_ws_free(&ws.K12_ws_y)
    knm_ws_free(&ws.K21_ws_x)
    knm_ws_free(&ws.K21_ws_y)

cdef void flag_changing_knm_workspaces(ModulatorWorkspace ws):
    cdef:
        NodeBeamParam q_p1i = ws.sim.trace[ws.P1i_id]
        NodeBeamParam q_p2i = ws.sim.trace[ws.P2i_id]

        bint is_changing = q_p1i.is_changing or q_p2i.is_changing

    # Transmission at port p1 -> p2
    ws.K12_ws_x.is_mm_changing = is_changing
    ws.K12_ws_y.is_mm_changing = is_changing

    if knm_ws_is_changing(&ws.K12_ws_x) or knm_ws_is_changing(&ws.K12_ws_y):
        LOGGER.info("%s.K12 is changing", ws.owner.name)

    # Transmission at port p2 -> p1
    ws.K21_ws_x.is_mm_changing = is_changing
    ws.K21_ws_y.is_mm_changing = is_changing

    if knm_ws_is_changing(&ws.K21_ws_x) or knm_ws_is_changing(&ws.K21_ws_y):
        LOGGER.info("%s.K21 is changing", ws.owner.name)

cdef void update_changing_knm_workspaces(ModulatorWorkspace ws) nogil:
    cdef:
        NodeBeamParam q_p1i = ws.sim.trace[ws.P1i_id]
        NodeBeamParam q_p1o = ws.sim.trace[ws.P1o_id]
        NodeBeamParam q_p2i = ws.sim.trace[ws.P2i_id]
        NodeBeamParam q_p2o = ws.sim.trace[ws.P2o_id]

        complex_t qx_p1o_matched_trns, qy_p1o_matched_trns
        complex_t qx_p2o_matched_trns, qy_p2o_matched_trns

    if ws.K12_ws_x.is_mm_changing:
        qx_p2o_matched_trns = q_p1i.qx
        knm_ws_recompute_mismatch(&ws.K12_ws_x, qx_p2o_matched_trns, q_p2o.qx)

    if ws.K12_ws_y.is_mm_changing:
        qy_p2o_matched_trns = q_p1i.qy
        knm_ws_recompute_mismatch(&ws.K12_ws_y, qy_p2o_matched_trns, q_p2o.qy)

    if ws.K21_ws_x.is_mm_changing:
        qx_p1o_matched_trns = q_p2i.qx
        knm_ws_recompute_mismatch(&ws.K21_ws_x, qx_p1o_matched_trns, q_p1o.qx)

    if ws.K21_ws_y.is_mm_changing:
        qy_p1o_matched_trns = q_p2i.qy
        knm_ws_recompute_mismatch(&ws.K21_ws_y, qy_p1o_matched_trns, q_p1o.qy)


cdef void compute_scattering_matrices(ModulatorWorkspace ws):
    # Transmission p1 -> p2
    if knm_ws_is_changing(&ws.K12_ws_x) or knm_ws_is_changing(&ws.K12_ws_y):
        compute_knm_matrix_bh(&ws.K12_ws_x, &ws.K12_ws_y, ws.sim.homs_view, ws.K12.data_view)
        reverse_gouy_phases(ws.K12.data_view, ws.sim.homs_view, &ws.K12_ws_x, &ws.K12_ws_y, ws.K12.data_view)

        if ws.sim.model_data.zero_K00:
            zero_tem00_phase(ws.K12.data_view, ws.K12.data_view)

    # Transmission p2 -> p1
    if knm_ws_is_changing(&ws.K21_ws_x) or knm_ws_is_changing(&ws.K21_ws_y):
        compute_knm_matrix_bh(&ws.K21_ws_x, &ws.K21_ws_y, ws.sim.homs_view, ws.K21.data_view)
        reverse_gouy_phases(ws.K21.data_view, ws.sim.homs_view, &ws.K21_ws_x, &ws.K21_ws_y, ws.K21.data_view)

        if ws.sim.model_data.zero_K00:
            zero_tem00_phase(ws.K21.data_view, ws.K21.data_view)
