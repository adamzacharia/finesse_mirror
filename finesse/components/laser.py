"""
Laser-type optical components for producing beams.
"""
import math

import numpy as np

from finesse.utilities.maths import zrotate
from finesse.element import model_parameter, Rebuild

from finesse.components.general import Connector, FrequencyGenerator
from finesse.components.matrixfill import laser_fill_rhs, laser_fill_signal
from finesse.components.node import NodeType, NodeDirection
from dataclasses import dataclass


@dataclass
class LaserWorkspace:
    Is = None
    fsrc = None


@model_parameter("P", 1, Rebuild.PlaneWave, units="W")
@model_parameter("phase", 0, Rebuild.PlaneWave, units="degrees")
@model_parameter("f", 0, Rebuild.Frequencies & Rebuild.PlaneWave, units="Hz")
class Laser(Connector, FrequencyGenerator):
    """
    An object which produces a beam with associated
    properties such as power and frequency.
    """

    def __init__(self, name, P=1, f=0, phase=0):
        """
        Constructs a new `Laser` instance with the specified properties.

        Parameters
        ----------
        name : str
            Name of the laser instance.

        P : float, optional
            Power of the laser (in Watts), defaults to 1 W.

        f : float or :class:`.Frequency`, optional
            Frequency-offset of the laser from the default (in Hz) or
            :class:`.Frequency` object. Defaults to 0 Hz offset.

        phase : float, optional
            Phase-offset of the laser from the default, defaults to zero.
        """
        Connector.__init__(self, name)
        FrequencyGenerator.__init__(self)

        self._add_port("p1", NodeType.OPTICAL)
        self.p1._add_node("i", NodeDirection.INPUT)
        self.p1._add_node("o", NodeDirection.OUTPUT)

        # Modulation inputs
        self._add_port("amp_sig", NodeType.ELECTRICAL)
        self.amp_sig._add_node("i", NodeDirection.INPUT)
        self.amp_sig._add_node("o", NodeDirection.OUTPUT)
        self._add_port("phase_sig", NodeType.ELECTRICAL)
        self.phase_sig._add_node("i", NodeDirection.INPUT)
        self.phase_sig._add_node("o", NodeDirection.OUTPUT)
        self._add_port("freq_sig", NodeType.ELECTRICAL)
        self.freq_sig._add_node("i", NodeDirection.INPUT)
        self.freq_sig._add_node("o", NodeDirection.OUTPUT)

        self._register_node_coupling(self.amp_sig.i, self.p1.o)
        self._register_node_coupling(self.phase_sig.i, self.p1.o)
        self._register_node_coupling(self.freq_sig.i, self.p1.o)

        self.f = f

        self.P = P
        self.phase = phase

        self.__power_coeffs = {(0, 0): 1.0 + 0j}
        self.__workspace = {}

    def _source_frequencies(self):
        return [self.f.ref]

    @property
    def power_coeffs(self):
        return self.__power_coeffs

    def tem(self, n, m, factor, phase=0.0):
        if not self._model.is_modal:
            raise ValueError(f"model is not modal, cannot set TEMs for laser: {self}")
        if n + m > self._model.maxtem:
            raise ValueError("n + m larger than maximum order for TEM.")
        self.__power_coeffs[(n, m)] = zrotate(
            complex(math.sqrt(factor), 0), math.radians(phase)
        )

    def _update_tem_gouy_phases(self, sim, force=False):
        if not force and not self._model._trace_changed:
            return

        qx, qy, _ = sim.model.last_trace[self.p1.o]

        if sim.model.phase_config.ZERO_TEM00_GOUY:
            phase00 = 0.5 * qx.gouy() + 0.5 * qy.gouy()
        else:
            phase00 = 0.0

        # normalise input fields to overall power
        s = np.sqrt(np.sum(np.abs(np.array(list(self.__power_coeffs.values()))) ** 2))
        for n, m in self.__power_coeffs:
            self.__power_coeffs[(n, m)] /= s

        # set correct Gouy phase
        for (n, m), pc in self.__power_coeffs.items():
            phase = (n + 0.5) * qx.gouy() + (m + 0.5) * qy.gouy()
            self.__power_coeffs[(n, m)] = zrotate(pc, phase - phase00)

    def _on_unbuild(self, sim):
        if sim in self.__workspace:
            del self.__workspace[sim]

    def _on_build(self, sim):
        ws = sim.ws[self] = LaserWorkspace()

        ws.Is = np.eye(sim.nhoms, dtype=np.complex128)
        ws.fsrc = None

        # Let's get the correct frequency references from the simulation for filling later
        if self.f.is_tunable:
            # if it's tunable we want to look for the symbol that is just this
            # lasers frequency, as it will be changing
            for f in sim.frequencies:
                if f.symbol == self.f.ref:
                    ws.fsrc = f
                    break
        else:
            # otherwise do some value comparisons
            for f in sim.frequencies:
                if float(f.f) == float(self.f):
                    ws.fsrc = f
                    break

        # Didn't find a Frequency bin for this laser in carrier simulation
        if not sim.is_audio:
            assert ws.fsrc is not None

        # if sim.is_modal: self._update_tem_gouy_phases(sim)

    def _fill_matrix(self, sim):
        if not sim.is_audio:
            return

        values, is_changing = self._eval_parameters()
        laser_fill_signal(self, sim, values)

    def _fill_rhs(self, sim):
        ws = sim.ws[self]
        if sim.is_audio:
            return  # no RHS signal injections heres

        values, is_changing = self._eval_parameters()

        fsrc = ws.fsrc
        laser_fill_rhs(self, sim, values, fsrc.index)

    def _fill_qnoise_rhs(self, sim):
        for freq in sim.frequencies:
            for hom in range(sim.nhoms):
                idx = sim.field(self.p1.o, freq.index, hom)
                # TODO: this should be max(UNIT_VACUUM, self.noise) once/if
                # laser noise attribute is implemented
                sim.Mq[idx] = (
                    sim.model._UNIT_VACUUM / 2 * (1 + freq.carrier.f / sim.model.f0)
                )

    def _couples_frequency(self, sim, connection, frequency_in, frequency_out):
        return (frequency_in == frequency_out) or (frequency_in is None)
