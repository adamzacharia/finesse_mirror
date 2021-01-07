from finesse.cmatrix cimport SubCCSView, SubCCSView2DArray
from finesse.cymath cimport complex_t
from finesse.cymath.complex cimport cexp, crotate, conj
from finesse.cymath.math cimport radians, cosh, sinh
from finesse.simulations.base cimport frequency_info_t, NodeBeamParam
from finesse.simulations cimport BaseSimulation
import numpy as np
cimport numpy as np
cimport cython

ctypedef (double*, double*, double*) ptr_tuple_3

cdef extern from "constants.h":
    long double PI
    double C_LIGHT
    double DEG2RAD
    double DB2R

cdef class SqueezerConnections:
    def __cinit__(self, BaseSimulation sim):
        pass

cdef class SqueezerNoiseSources:
    def __cinit__(self, BaseSimulation sim):
        self.P1o = SubCCSView2DArray(sim.num_frequencies, sim.num_frequencies)
        self.ptrs.P1o = <PyObject***>self.P1o.views

cdef class SqueezerValues(BaseCValues):
    def __init__(self):
        cdef ptr_tuple_3 ptr = (&self.db, &self.angle, &self.f)
        cdef tuple params = ("db","angle","f")
        self.setup(params, sizeof(ptr), <double**>&ptr)

cdef class SqueezerWorkspace(ConnectorWorkspace):
    def __init__(self, object owner, BaseSimulation sim, bint refill):
        super().__init__(owner, sim, refill, SqueezerConnections(sim), SqueezerValues(),
                SqueezerNoiseSources(sim))
        self.v = self.values
        self.ns = self.noise_sources


squeezer_fill_qnoise = FillFuncWrapper.make_from_ptr(c_squeezer_fill_qnoise)
cdef object c_squeezer_fill_qnoise(ConnectorWorkspace cws):
    r"""
    Fills the quantum noise right hand side (RHS) vector corresponding
    to the squeezed-light source `squeezer`.
    """
    cdef:
        SqueezerWorkspace ws = cws

        # Laser quantum noise injection
        complex_t n = ws.sim.model_data.UNIT_VACUUM / 2
        complex_t phs = crotate(1, 2 * radians(ws.v.angle))
        double r = ws.v.db * DB2R
        complex_t qn
        squeezer_noise_sources noises = ws.ns.ptrs
        frequency_info_t *ifreq
        frequency_info_t *ofreq

        Py_ssize_t i

    for i in range(ws.sim.num_frequencies):
        ifreq = &(ws.sim.frequency_info[i])
        if ifreq.audio_carrier_index != ws.fsrc_car_idx:
            (<SubCCSView>noises.P1o[ifreq.index][ifreq.index]).fill_za(n)
            continue
        for j in range(ws.sim.num_frequencies):
            ofreq = &(ws.sim.frequency_info[j])
            if ofreq.audio_carrier_index != ws.fsrc_car_idx:
                continue
            # Reflections

            if ws.sim.frequencies[i].audio_order > 0:
                if i == j:
                    qn = n * cosh(2 * r)
                else:
                    qn = n * sinh(2 * r) * phs
            else:
                if i == j:
                    qn = conj(n * cosh(2 * r))
                else:
                    qn = conj(n * sinh(2 * r) * phs)

            (<SubCCSView>noises.P1o[ifreq.index][ofreq.index]).fill_za(qn)


squeezer_fill_rhs = FillFuncWrapper.make_from_ptr(c_squeezer_fill_rhs)
cdef object c_squeezer_fill_rhs(ConnectorWorkspace cws):
    cdef:
        SqueezerWorkspace ws = <SqueezerWorkspace>cws

    if not ws.sim.is_modal:
        ws.sim.set_source_fast(
            ws.node_id, ws.fsrc_car_idx, 0, 0,
        )
    else:
        for i in range(ws.sim.model_data.num_HOMs):
            ws.sim.set_source_fast(
                ws.node_id, ws.fsrc_car_idx, i, 0,
            )
