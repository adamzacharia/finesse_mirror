"""
Laser-type optical components for producing beams.
"""

import numpy as np

from ..frequency import SourceFrequency, Frequency
from ..utilities.maths import z_rotate_phase
from .general import Connector, FrequencyGenerator
from .node import NodeType, NodeDirection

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

        f : float or :class:`.SourceFrequency` or :class:`.Frequency`, optional
            Frequency-offset of the laser from the default (in Hz) or
            :class:`.SourceFrequency` or :class:`.Frequency` object.
            Defaults to 0 Hz offset.

        phase : float, optional
            Phase-offset of the laser from the default, defaults to zero.
        """
        Connector.__init__(self, name)
        FrequencyGenerator.__init__(self)

        self._add_port('n1', NodeType.OPTICAL)
        self.n1._add_node("i", NodeDirection.INPUT)
        self.n1._add_node("o", NodeDirection.OUTPUT)

        # Modulation inputs
        self._add_port('amp_sig', NodeType.ELECTRICAL)
        self.amp_sig._add_node("i", NodeDirection.INPUT)
        self.amp_sig._add_node("o", NodeDirection.OUTPUT)
        self._add_port('phase_sig', NodeType.ELECTRICAL)
        self.phase_sig._add_node("i", NodeDirection.INPUT)
        self.phase_sig._add_node("o", NodeDirection.OUTPUT)
        self._add_port('freq_sig', NodeType.ELECTRICAL)
        self.freq_sig._add_node("i", NodeDirection.INPUT)
        self.freq_sig._add_node("o", NodeDirection.OUTPUT)

        self._register_node_coupling(self.amp_sig.i, self.n1.o)
        self._register_node_coupling(self.phase_sig.i, self.n1.o)
        self._register_node_coupling(self.freq_sig.i, self.n1.o)

        if isinstance(f, Frequency):
            pass
        elif isinstance(f, SourceFrequency):
            f = Frequency.from_source(f)
        else:
            f = SourceFrequency(self.name + "_carrier", f)
            f = Frequency.from_source(f)
        self._register_frequency(f)
        self.__f = f

        self.__P = P
        self.__phase = phase
        self.__power_coeffs = {(0, 0) : 1.0 + 0j}

    @property
    def P(self):
        """The power of the laser (in Watts).

        :getter: Returns the laser power.
        :setter: Sets the laser power.
        """
        return self.__P

    @P.setter
    def P(self, value): self.__P = value

    @property
    def phase(self):
        """The phase of the laser.

        :getter: Returns the laser phase.
        :setter: Sets the laser phase.
        """
        return self.__phase

    @phase.setter
    def phase(self, value): self.__phase = value

    @property
    def f(self):
        """The frequency-offset of the laser (in Hz).

        :getter: Returns the laser frequency-offset.
        :setter: Sets the laser frequency-offset.
        """
        return self.__f.f

    @f.setter
    def f(self, value): self.__f.f = value

    @property
    def power_coeffs(self):
        return self.__power_coeffs

    def tem(self, n, m, factor, phase=0.0):
        if not self._model.is_modal:
            raise ValueError(f"model is not modal, cannot set TEMs for laser: {self}")
        if n + m > self._model.maxtem:
            raise ValueError("n + m larger than maximum order for TEM.")
        self.__power_coeffs[(n, m)] = z_rotate_phase(complex(np.sqrt(factor), 0), np.radians(phase))

    def _on_build(self, sim):
        self.__f = self.getf(self.__f.name)
        self.__I = np.eye(len(sim.homs) if sim.is_modal else 1, dtype=np.complex128)

        # TODO: (sjr) should these normalisations happen in _on_build?

        if sim.is_modal:
            # normalise input fields to overall power
            s = np.sum(np.array(list(self.__power_coeffs.values())))
            for pc in self.__power_coeffs.values():
                pc /= np.sqrt(s)

            # set correct Gouy phase
            qx, qy, _ = sim.model.last_trace.data.get(self.n1.o, (None, None, None))
            if qx is None or qy is None:
                raise RuntimeError(f"unable to retrieve beam parameters of node: {self.n1.o}"
                                   f"at laser: {self}")
            phase00 = 0.5 * qx.gouy() + 0.5 * qy.gouy()

            for (n, m), pc in self.__power_coeffs.items():
                phase = (n + 0.5) * qx.gouy() + (m + 0.5) * qy.gouy()
                pc = z_rotate_phase(pc, phase - phase00)


    def _fill_matrix(self, sim, carrier=None):
        if not sim.is_audio:
            return
        # TODO: HOMs can have different input powers, so we'll need to account
        # for that.

        if sim.is_modal: homs = sim.homs
        else: homs = ["00"]

        for freq in sim.frequencies:
            for i, hom in enumerate(homs):
                if freq.carrier != self.__f:
                    continue
                car = carrier.out[carrier.field(self.n1.o, self.__f.index, i)]
                #print(hom)
                #print(f"\t{car}")

                # As we carry the conjugate of the lower sideband everywhere, we
                # have to use the conjugate of the carrier
                if (freq.order < 0):
                    car = car.conj()

                # factor in power coefficient map corresponding to hom string
                # defaulting to 0+0j if not in power_coeffs
                pc = self.__power_coeffs.get((int(hom[0]), int(hom[1])), 0 + 0j)

                # Common prefactor on modulations
                # EPSILON0_C converts from volts to watts (TODO: check this)
                # 0.5 comes from a common factor of m/2
                factor = sim.model._EPSILON0_C * 0.5

                # For explanations of the below equations, see in the manual
                # "Input fields or the 'right hand side' vector".
                amp_sig = 0.5
                phase_sig = np.exp(1j * freq.order * np.pi / 2)
                freq_sig = np.exp(1j * (np.pi / 2 - freq.order * np.pi / 2))
                freq_sig /= 4 * np.pi**2 * sim.model.fsig.f

                np.multiply(car * pc * factor * amp_sig,
                            self.__I,
                            out=sim[(self, "amp_sig.i->n1.o", None, freq)][:])

                np.multiply(car * factor * phase_sig,
                            self.__I,
                            out=sim[(self, "phase_sig.i->n1.o", None, freq)][:])

                np.multiply(car * factor * freq_sig,
                            self.__I,
                            out=sim[(self, "freq_sig.i->n1.o", None, freq)][:])

    def _fill_rhs(self, sim, carrier=None):
        if sim.is_audio:
            return  # no RHS signal injections here

        # Carrier laser injection
        Ein = (np.sqrt(2*self.P/self._model._EPSILON0_C)
               * np.exp(1j*np.deg2rad(self.phase)))

        if sim.is_modal: homs = sim.homs
        else: homs = ["00"]

        for i, hom in enumerate(homs):
            # TODO: (sjr) I think this is adding power beyond Laser.P value,
            #       need to fix this with normalisations
            pc = self.__power_coeffs.get((int(hom[0]), int(hom[1])), 0 + 0j)
            sim.M().set_rhs(sim.field(self.n1.o, self.__f.index, i), Ein*pc)

    def _fill_qnoise_rhs(self, sim):
        if sim.is_modal:
            Nhom = len(sim.homs)
        else:
            Nhom = 1
        for freq in sim.frequencies:
            for hom in range(Nhom):
                idx = sim.field(self.n1.o, freq.index, hom)
                # TODO: this should be max(UNIT_VACUUM, self.noise) once/if
                # laser noise attribute is implemented
                sim.Mq[idx] = sim.model._UNIT_VACUUM / 2 * (1 + freq.carrier.f / sim.model.f0)

    def _couples_frequency(self, connection, frequency_in, frequency_out):
        return (frequency_in == frequency_out) or (frequency_in is None)
