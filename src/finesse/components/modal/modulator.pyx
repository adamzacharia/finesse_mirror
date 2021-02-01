from finesse.cymath cimport complex_t
from finesse.cymath.complex cimport conj, cexp
from finesse.cymath.math cimport exp, sqrt, cos, sin, asin, isfinite
from finesse.cymath.math cimport radians
from finesse.simulations.base cimport NodeBeamParam
from finesse.simulations.basematrix cimport CarrierSignalMatrixSimulation, MatrixSystemSolver
from finesse.frequency cimport frequency_info_t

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


cdef class ModulatorWorkspace(KnmAutoConnectorWorkspace):
    def __init__(self, object owner, CarrierSignalMatrixSimulation sim, bint refill):
        from finesse.components.workspace import Connections
        super().__init__(owner, sim, refill, refill, Connections(), Connections())

        self.P1i_id = sim.carrier.node_id(owner.p1.i)
        self.P1o_id = sim.carrier.node_id(owner.p1.o)
        self.P2i_id = sim.carrier.node_id(owner.p2.i)
        self.P2o_id = sim.carrier.node_id(owner.p2.o)
        

def modulator_fill(object modulator, ModulatorWorkspace ws, MatrixSystemSolver mtx, connections, dict values, dict cporders, unicode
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
        if quantum_fill:
            if f1.index == f2.index:
                with mtx.component_edge_fill3(ws.owner_id, connections.P1i_P2o_idx, f1.index, f2.index) as mat:
                    mat[:] = 1
                with mtx.component_edge_fill3(ws.owner_id, connections.P2i_P1o_idx, f1.index, f2.index) as mat:
                    mat[:] = 1
            else:
                with mtx.component_edge_fill3(ws.owner_id, connections.P1i_P2o_idx, f1.index, f2.index) as mat:
                    mat[:] = 0
                with mtx.component_edge_fill3(ws.owner_id, connections.P2i_P1o_idx, f1.index, f2.index) as mat:
                    mat[:] = 0
        else:
            with mtx.component_edge_fill3(ws.owner_id, connections.P1i_P2o_idx, f1.index, f2.index) as mat:
                mat[:] = factors_12[_order][:]
            with mtx.component_edge_fill3(ws.owner_id, connections.P2i_P1o_idx, f1.index, f2.index) as mat:
                mat[:] = factors_21[_order][:]
