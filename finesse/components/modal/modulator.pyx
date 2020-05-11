from finesse.components.matrixfill cimport ConnectorWorkspace, BaseCValues, FillFuncWrapper
from finesse.components.matrixfill import Connections
from finesse.simulations.base cimport frequency_info_t, BaseSimulation

from finesse.cmath.cmath cimport conj, cexp, exp, sqrt, cos, sin, asin, isfinite, complex_t, Math

import numpy as np
cimport numpy as np
from scipy.special import jn

cdef extern from "../constants.h":
    long double PI
    double C_LIGHT
    double DEG2RAD

cdef class ModulatorWorkspace(ConnectorWorkspace):
    def __init__(self, object owner, BaseSimulation sim, bint refill):
        super().__init__(owner, sim, refill, Connections(sim))


def modulator_fill(object modulator, ModulatorWorkspace ws, dict values, dict cporders, unicode mod_type):
    cdef:
        double phi = Math.radians(values["phase"])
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
        with sim.component_edge_fill3(ws.owner_id, ws.connections.P1i_P2o_idx, f1.index, f2.index, False) as mat:
            mat[:] = factors_12[_order][:]
        with sim.component_edge_fill3(ws.owner_id, ws.connections.P2i_P1o_idx, f1.index, f2.index, False) as mat:
            mat[:] = factors_21[_order][:]
