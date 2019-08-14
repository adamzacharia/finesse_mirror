"""
Optical components performing modulation of beams.
"""

import numpy as np

from finesse.components.general import InteractionType, Connector, FrequencyGenerator
from finesse.components.node import NodeType, NodeDirection
from finesse.element import ModelElement, model_parameter, Rebuild

@model_parameter('f',     None, Rebuild.Frequencies & Rebuild.PlaneWave)
@model_parameter('midx',  None, Rebuild.PlaneWave)
@model_parameter('phase', None, Rebuild.PlaneWave)
class Modulator(Connector, FrequencyGenerator):
    """
    A class representing a modulator optical component with associated
    properties such as modulation frequency, index and order.
    """
    def __init__(self, name, f, midx, order=1, mod_type="pm", phase=0):
        """Constructs a new `Modulator` with the specified properties.

        Parameters
        ----------
        name : str
            Name of newly created `Modulator` instance.

        f : float or :class:`.SourceFrequency` or :class:`.Frequency`, optional
            Frequency of the modulation (in Hz) or :class:`.SourceFrequency` or
            :class:`.Frequency` object.

        midx : float
            Modulation index, >= 0.

        order : int, optional
            Maximum order of modulations to produce. Must be 1 for
            amplitude modulation. Defaults to 1.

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
        self.phase = phase

        self.order = order
        self.mod_type = mod_type

        self._add_port("p1", NodeType.OPTICAL)
        self.p1._add_node('i', NodeDirection.INPUT)
        self.p1._add_node('o', NodeDirection.OUTPUT)

        self._add_port("p2", NodeType.OPTICAL)
        self.p2._add_node('i', NodeDirection.INPUT)
        self.p2._add_node('o', NodeDirection.OUTPUT)

        self.__coupling_orders = {}

        # optic to optic couplings
        self._register_node_coupling(self.p1.i, self.p2.o,
                                     interaction_type=InteractionType.TRANSMISSION)
        self._register_node_coupling(self.p2.i, self.p1.o,
                                     interaction_type=InteractionType.TRANSMISSION)

    def _modulation_frequencies(self):
        orders = list(range(-self.order, 1+self.order))
        orders.pop(self.order) # remove 0
        fm = np.dot(self.f.ref, orders)
        return fm

    def _couples_frequency(self, sim, connection, f_in, f_out):
        if f_in == f_out:
            return True
        elif (f_in, f_out) in self.__coupling_orders[sim]:
            return True
        elif (f_out, f_in) in self.__coupling_orders[sim]:
            return True
        else:
            return False

    # def _on_add(self, model):
    #     for order in range(1, self.order + 1):
    #         self._register_frequency(Frequency.modulation(self.f, order))
    #         self._register_frequency(Frequency.modulation(self.f, -order))

    @property
    def f(self):
        """:class:`.SourceFrequency` representing modulation.

        Returns
        -------
        :class:`.SourceFrequency`
            The modulation frequency.
        """
        return self.__f

    @f.setter
    def f(self, value):
        self.__f = value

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
        self.__coupling_orders[sim] = {}

        self.__I = np.eye(sim.homs.shape[0], dtype=np.complex128)

        for f1 in sim.frequencies:
            self.__coupling_orders[sim][f1, f1] = 0
            for f2 in sim.frequencies:
                df = f2.f - f1.f
                order = df / self.f.eval()
                if type(order) is not float:
                    order = order.eval()

                if not order.is_integer(): continue

                order = round(order)
                if abs(order) <= self.order:
                    self.__coupling_orders[sim][f1, f2] = order
                    self.__coupling_orders[sim][f2, f1] = -order

    def _on_unbuild(self, sim):
        if sim in self.__coupling_orders: del self.__coupling_orders[sim]
        
    def _update_source_frequency(self, sim, freq):
        cporder = self.__coupling_orders[sim]

        for f2 in self._frequencies():
            if (freq, f2) not in cporder:
                continue

            df = f2.f - freq.f
            order = df / self.f.f.eval()

            if not order.is_integer(): continue

            order = round(order)

            if abs(order) <= self.order:
                cporder[freq, f2] = order
                cporder[f2, freq] = -orders

    def _fill_matrix(self, sim, carrier=None):
        from scipy.special import jn
        # TODO: Test phases
        p1p2 = "p1.i->p2.o"
        p2p1 = "p2.i->p1.o"
        orders = np.zeros(2 * self.order + 1)
        cporders  = self.__coupling_orders[sim]

        for i in range(-self.order, self.order + 1):
            orders[i] = i

        if self.mod_type == "am":
            factors = (self.midx.eval() / 4) * np.exp(1j * self.phase.value * orders)
            factors[0] = 1 - self.midx.eval() / 2
        elif self.mod_type == "pm":
            factors = np.array(jn(orders, self.midx.eval()), dtype=np.complex128)
            factors *= np.exp(-1j * (self.phase.value - np.pi / 2) * orders)

        factors = np.multiply.outer(factors, self.__I)

        for (f1, f2), order in cporders.items():
            sim[(self, p1p2, f1, f2)][:] = factors[order][:]
            sim[(self, p2p1, f1, f2)][:] = factors[order][:]
