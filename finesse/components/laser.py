"""
Laser-type optical components for producing beams.
"""
import math

import numpy as np

from finesse.utilities.maths import zrotate, gouy_phase
from finesse.element import model_parameter, Rebuild

from finesse.components.general import Connector, FrequencyGenerator
from finesse.components.modal.laser import (
    laser_fill_rhs,
    laser_fill_signal,
    LaserWorkspace,
)
from finesse.components.node import NodeType, NodeDirection


@model_parameter("P", 1, Rebuild.PlaneWave, units="W")
@model_parameter("phase", 0, Rebuild.PlaneWave, units="degrees")
@model_parameter("f", 0, Rebuild.Frequencies & Rebuild.PlaneWave, units="Hz")
class Laser(Connector, FrequencyGenerator):
    """Represents a laser producing a beam with associated properties such as power and frequency.

    Parameters
    ----------
    name : str
        Name of the newly created laser.

    P : float, optional
        Power of the laser (in Watts), defaults to 1 W.

    f : float or :class:`.Frequency`, optional
        Frequency-offset of the laser from the default (in Hz) or
        :class:`.Frequency` object. Defaults to 0 Hz offset.

    phase : float, optional
        Phase-offset of the laser from the default, defaults to zero.
    """

    def __init__(self, name, P=1, f=0, phase=0):
        Connector.__init__(self, name)
        FrequencyGenerator.__init__(self)

        self._add_port("p1", NodeType.OPTICAL)
        self.p1._add_node("i", NodeDirection.INPUT)
        self.p1._add_node("o", NodeDirection.OUTPUT)

        # Modulation inputs
        self._add_port("amp", NodeType.ELECTRICAL)
        self.amp._add_node("i", NodeDirection.INPUT)
        self.amp._add_node("o", NodeDirection.OUTPUT)
        self._add_port("phs", NodeType.ELECTRICAL)
        self.phs._add_node("i", NodeDirection.INPUT)
        self.phs._add_node("o", NodeDirection.OUTPUT)
        self._add_port("frq", NodeType.ELECTRICAL)
        self.frq._add_node("i", NodeDirection.INPUT)
        self.frq._add_node("o", NodeDirection.OUTPUT)

        self._register_node_coupling("SIGAMP_P1o", self.amp.i, self.p1.o)
        self._register_node_coupling("SIGPHS_P1o", self.phs.i, self.p1.o)
        self._register_node_coupling("SIGFRQ_P1o", self.frq.i, self.p1.o)

        self.f = f
        self.P = P
        self.phase = phase
        self.__power_coeffs = {(0, 0): 1.0 + 0j}

    def _source_frequencies(self):
        return [self.f.ref]

    @property
    def power_coeffs(self):
        return self.__power_coeffs

    def tem(self, n, m, factor, phase=0.0):
        if not self._model.is_modal:
            raise ValueError(f"model is not modal, cannot set TEMs for laser: {self!r}")
        if n + m > self._model.maxtem:
            raise ValueError("n + m larger than maximum order for TEM.")
        self.__power_coeffs[(n, m)] = zrotate(
            complex(math.sqrt(factor), 0), math.radians(phase)
        )

    # TODO (sjr) This needs to be Cythonised now
    def _update_tem_gouy_phases(self, sim, force=False):
        if not force and not self._model._trace_changed:
            return

        qx, qy, _ = sim.model.last_trace[self.p1.o]

        if sim.model.phase_config.ZERO_TEM00_GOUY:
            phase00 = 0.5 * gouy_phase(qx.q) + 0.5 * gouy_phase(qy.q)
        else:
            phase00 = 0.0

        # normalise input fields to overall power
        s = np.sqrt(np.sum(np.abs(np.array(list(self.__power_coeffs.values()))) ** 2))
        for n, m in self.__power_coeffs:
            self.__power_coeffs[(n, m)] /= s

        # set correct Gouy phase
        for (n, m), pc in self.__power_coeffs.items():
            phase = (n + 0.5) * gouy_phase(qx.q) + (m + 0.5) * gouy_phase(qy.q)
            self.__power_coeffs[(n, m)] = zrotate(pc, phase - phase00)

    def __find_src_freq(self, sim):
        # if it's tunable we want to look for the symbol that is just this
        # lasers frequency, as it will be changing
        for f in sim.frequencies:
            if f.symbol == self.f.ref:
                return f
        return None

    def _get_workspace(self, sim):
        ws = LaserWorkspace(self, sim, True)
        ws.node_id = sim.node_id(self.p1.o)
        ws.Is = np.eye(sim.nhoms, dtype=np.complex128)
        ws.fsrc_car_idx = -1

        if not sim.is_audio:
            # Carrier just fills RHS
            ws.set_fill_rhs_fn(laser_fill_rhs)
            fsrc = self.__find_src_freq(sim)
            # Didn't find a Frequency bin for this laser in carrier simulation
            if fsrc is None:
                raise Exception(
                    f"Could not find a frequency bin at {self.f} for {self}"
                )
            ws.fsrc_car_idx = fsrc.index

            if sim.is_modal:
                scaling = 0
                ws.power_coeffs = np.zeros(sim.model_data.num_HOMs, dtype=np.complex128)
                for i in range(sim.model_data.num_HOMs):
                    n = sim.model_data.homs_view[i][0]
                    m = sim.model_data.homs_view[i][1]

                    ws.power_coeffs[i] = self.power_coeffs.get((n, m), 0j)
                    scaling += abs(ws.power_coeffs[i]) ** 2

                for i in range(sim.model_data.num_HOMs):
                    ws.power_coeffs[i] /= np.sqrt(scaling)

        else:
            # Audio sim requies matrix filling
            # for signal couplings
            ws.set_fill_fn(laser_fill_signal)
            fsrc = self.__find_src_freq(sim.DC)
            # Didn't find a Frequency bin for this laser in carrier simulation
            if fsrc is None:
                raise Exception(
                    f"Could not find a frequency bin in carrier sim at {self.f} for {self}"
                )
            ws.fsrc_car_idx = fsrc.index
            sb = tuple(
                (f for f in sim.frequencies if f.audio_carrier_index == fsrc.index)
            )
            if len(sb) != 2:
                raise Exception(
                    f"Only something other than two audio sidebands {sb} for carrier {fsrc}"
                )
            ws.fcar_sig_sb_idx = (sb[0].index, sb[1].index)

        # if sim.is_modal: self._update_tem_gouy_phases(sim)
        return ws

    def _fill_qnoise_rhs(self, sim):
        for freq in sim.frequencies:
            for hom in range(sim.nhoms):
                idx = sim.field(self.p1.o, freq.index, hom)
                # TODO: this should be max(UNIT_VACUUM, self.noise) once/if
                # laser noise attribute is implemented
                sim.Mq[idx] = (
                    sim.model._UNIT_VACUUM / 2 * (1 + freq.carrier.f / sim.model.f0)
                )

    def _couples_frequency(self, ws, connection, frequency_in, frequency_out):
        return (frequency_in == frequency_out) or (frequency_in is None)
