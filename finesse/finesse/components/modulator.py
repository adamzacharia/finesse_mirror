"""
Optical components performing modulation of beams.
"""

import numpy as np
from scipy.special import j0, jn
from .general import CouplingType, InteractionType, Connector, FrequencyGenerator, NodeDirection, NodeType


class Modulator(Connector, FrequencyGenerator):
    """
    A class representing a modulator optical component with associated
    properties such as modulation frequency, index and order.
    """
    def __init__(self, name, f, midx, order=1, mod_type="am", phase=0):
        """
        Constructs a new `Modulator` with the specified properties.

        Parameters
        ----------
        name : str
            Name of newly created `Modulator` instance.

        f : float
            Frequency of modulation (in Hz).

        midx : float
            Modulation index between 0-1.

        order : int, optional
            Maximum order of modulations to produce. Must be 1 for amplitude
            modulation. Defaults to 1.

        mod_type : str, optional
            Modulation type, either 'am' (:ref:`amplitude
            modulation<amp_mod>`) or 'pm' (:ref:`phase
            modulation<phase_mod>`). Defaults to 'am'.

        phase : float, optional
            Relative phase of modulation (in degrees). Defaults to 0.
        """
        Connector.__init__(self, name)
        FrequencyGenerator.__init__(self)

        if mod_type == "am" and order > 1:
            raise ValueError("Amplitude modulation can only have order 1")
        self.f = f
        self.midx = midx
        self.order = order
        self.mod_type = mod_type
        self.phase = phase

        self._add_port("n1", NodeType.OPTICAL)
        self.n1._add_node('i', NodeDirection.INPUT)
        self.n1._add_node('o', NodeDirection.OUTPUT)

        self._add_port("n2", NodeType.OPTICAL)
        self.n2._add_node('i', NodeDirection.INPUT)
        self.n2._add_node('o', NodeDirection.OUTPUT)

        # optic to optic couplings
        self._register_node_coupling(self.n1.i, self.n2.o,
                                     interaction_type=InteractionType.TRANSMISSION)
        self._register_node_coupling(self.n2.i, self.n1.o,
                                     interaction_type=InteractionType.TRANSMISSION)

    def _couples_frequency(self, connection, f_in, f_out):
        if f_in.carrier is not None:
            # This is a signal simulation, so don't do any modulation of
            # sidebands
            if f_in.f == f_out.f and f_in.order == f_out.order:
                return True
            return False
        df = f_in.f - f_out.f
        order = df / self.f
        # TODO: Does this work for non-integer frequencies?
        if order.is_integer() and np.abs(order) <= self.order - np.abs(f_in.order):
            return True
        return False

    def _on_add(self, model):
        for order in range(1, self.order + 1):
            self._register_frequency(self.name + str(order), self.f * order,
                                     order)

    @property
    def f(self):
        """Frequency of modulation (in Hz).

        Returns
        -------
        float
            The modulation frequency.
        """
        return self.__f

    @f.setter
    def f(self, value):
        self.__f = float(value)

    @property
    def order(self):
        """The maximum order of modulations produced by
        the modulator.

        Returns
        -------
        int
            The maximum modulation order.
        """
        return self.__order

    @order.setter
    def order(self, value):
        self.__order = int(value)

    @property
    def phase(self):
        """The relative phase of modulation (in degrees).

        Returns
        -------
        float
            Relative modulation phase of the modulator.
        """
        np.rad2deg(self.__phase)

    @phase.setter
    def phase(self, value):
        self.__phase = np.radians(value)

    def _on_build(self, sim):
        self.__I = np.eye(len(self._model.homs), dtype=np.complex128)

    def _fill_matrix(self, sim, carrier=None):
        # TODO: Test phases
        for freq1 in sim.frequencies.values():
            if self.mod_type == "am":
                np.multiply(
                    1 - self.midx / 2,
                    self.__I,
                    out=sim[(self, "n1.i->n2.o", freq1, freq1)][:])
                np.multiply(
                    1 - self.midx / 2,
                    self.__I,
                    out=sim[(self, "n2.i->n1.o", freq1, freq1)][:])
            elif self.mod_type == "pm":
                np.multiply(
                    j0(self.midx),
                    self.__I,
                    out=sim[(self, "n1.i->n2.o", freq1, freq1)][:])
                np.multiply(
                    j0(self.midx),
                    self.__I,
                    out=sim[(self, "n2.i->n1.o", freq1, freq1)][:])

            if sim.is_audio:
                # Don't create modulations of signal sidebands
                continue

            for freq2 in sim.frequencies.values():
                if freq2 == freq1:
                    continue
                df = freq1.f - freq2.f
                order = df / self.f
                # TODO: Does this work for non-integer frequencies?
                if not order.is_integer() or np.abs(order) + np.abs(freq1.order) > self.order:
                    continue
                if self.mod_type == "am":
                    if order != 1 and order != -1:
                        continue
                    np.multiply(
                        (self.midx / 4) * np.exp(1j * self.__phase * order),
                        self.__I,
                        out=sim[(self, "n1.i->n2.o", freq1, freq2)][:])
                    np.multiply(
                        (self.midx / 4) * np.exp(1j * self.__phase * order),
                        self.__I,
                        out=sim[(self, "n2.i->n1.o", freq1, freq2)][:])
                elif self.mod_type == "pm":
                    # TODO: Why is this (-1)**order needed?
                    # TODO: Why np.exp(-1j)? Original source seems to have +1j
                    np.multiply(
                        (-1)**order * jn(order, self.midx)
                        * np.exp(-1j * (self.__phase + np.pi/2) * order),
                        self.__I,
                        out=sim[(self, "n1.i->n2.o", freq1, freq2)][:])
                    np.multiply(
                        (-1)**order * jn(order, self.midx)
                        * np.exp(-1j * (self.__phase + np.pi/2) * order),
                        self.__I,
                        out=sim[(self, "n2.i->n1.o", freq1, freq2)][:])
