"""
Optical components performing modulation of beams.
"""
import logging

import numpy as np

from finesse.components.general import InteractionType, Connector, FrequencyGenerator
from finesse.components.node import NodeType, NodeDirection
from finesse.components.modal.modulator import modulator_fill, ModulatorWorkspace
from finesse.parameter import model_parameter, info_parameter, Rebuild
from finesse.utilities import refractive_index

LOGGER = logging.getLogger(__name__)


@model_parameter(
    "f", "Frequency", None, Rebuild.Frequencies & Rebuild.PlaneWave, units="Hz"
)
@model_parameter("midx", "Index", None, Rebuild.PlaneWave)
@model_parameter("phase", "Phase", None, Rebuild.PlaneWave, units="degrees")
@info_parameter("order", "Order")
@info_parameter("mod_type", "Modulation type")
@info_parameter("positive_only", "Positive only")
class Modulator(Connector, FrequencyGenerator):
    """Represents a modulator optical component with associated properties such as modulation \
    frequency, index and order.

    Parameters
    ----------
    name : str
        Name of newly created modulator.

    f : float or :class:`.Frequency`, optional
        Frequency of the modulation (in Hz) or :class:`.Frequency` object.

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

    positive_only : bool, optional
        If True, only produce positive-frequency sidebands. Defaults to False.
    """

    def __init__(
        self, name, f, midx, order=1, mod_type="pm", phase=0, positive_only=False
    ):
        Connector.__init__(self, name)
        FrequencyGenerator.__init__(self)

        if mod_type == "am" and order > 1:
            raise ValueError("Amplitude modulation can only have order 1")

        self.f = f
        self.midx = midx
        self.phase = phase

        self.order = order
        self.mod_type = mod_type
        self.positive_only = bool(positive_only)

        self._add_port("p1", NodeType.OPTICAL)
        self.p1._add_node("i", NodeDirection.INPUT)
        self.p1._add_node("o", NodeDirection.OUTPUT)

        self._add_port("p2", NodeType.OPTICAL)
        self.p2._add_node("i", NodeDirection.INPUT)
        self.p2._add_node("o", NodeDirection.OUTPUT)

        # optic to optic couplings
        self._register_node_coupling(
            "P1i_P2o",
            self.p1.i,
            self.p2.o,
            interaction_type=InteractionType.TRANSMISSION,
        )
        self._register_node_coupling(
            "P2i_P1o",
            self.p2.i,
            self.p1.o,
            interaction_type=InteractionType.TRANSMISSION,
        )

        self.__freqs_changing = None
        self.__changing_check = set((self.midx, self.phase))

    def _modulation_frequencies(self):
        orders = list(range(-self.order, 1 + self.order))
        orders.pop(self.order)  # remove 0
        fm = np.dot(self.f.ref, orders)
        return fm

    def _couples_frequency(self, ws, connection, f_in, f_out):
        if f_in == f_out:
            return True
        elif (f_in, f_out) in ws.car_coupling_orders:
            return True
        elif (f_out, f_in) in ws.car_coupling_orders:
            return True
        elif (f_in, f_out) in ws.sig_coupling_orders:
            return True
        elif (f_out, f_in) in ws.sig_coupling_orders:
            return True
        else:
            return False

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

    def _get_workspace(self, sim):
        refill = (
            sim.carrier.any_frequencies_changing
            or (
                sim.signal.any_frequencies_changing if sim.signal is not None else False
            )
            or any(_.is_changing for _ in self.parameters)
        )

        ws = ModulatorWorkspace(self, sim, refill)
        # This assumes that nr1/nr2 cannot change during a simulation
        ws.nr1 = refractive_index(self.p1) or 1
        ws.nr2 = refractive_index(self.p2) or 1

        ws.carrier.set_fill_function(self._fill_carrier_matrix)
        ws.signal.set_fill_function(self._fill_signal_matrix)

        # TODO ddb : change this from a dict to an array, it should just be
        # doing a direct frequency index lookup to a boolean or something
        # rather than having to use `in` checks all the time.
        ws.sig_coupling_orders = {}
        ws.car_coupling_orders = {}

        def fn(mtx, coupling_orders):
            for f1 in mtx.optical_frequencies.frequencies:
                coupling_orders[f1, f1] = 0
                for f2 in mtx.optical_frequencies.frequencies:
                    df = f2.f - f1.f
                    order = df / float(self.f)
                    if hasattr(order, "eval"):
                        order = order.eval()

                    if not order.is_integer():
                        continue

                    order = int(round(order))

                    if abs(order) <= self.order:
                        coupling_orders[f1, f2] = order
                        coupling_orders[f2, f1] = -order

        fn(sim.carrier, ws.car_coupling_orders)
        if sim.signal:
            fn(sim.signal, ws.sig_coupling_orders)

        if sim.is_modal:
            ws.set_knm_info(
                "P1i_P2o",
                nr_from = ws.nr1,
                nr_to = ws.nr2,
                is_transmission = True
            )
            ws.set_knm_info(
                "P2i_P1o",
                nr_from = ws.nr2,
                nr_to = ws.nr1,
                is_transmission = True
            )

        return ws

    # TODO ddb this doesn't get called by anything, probably should
    # def _update_source_frequency(self, sim, freq):
    #     ws = sim.ws[self]
    #     for f2 in self._frequencies():
    #         if (freq, f2) not in ws.coupling_orders:
    #             continue
    #         df = f2.f - freq.f
    #         order = df / self.f.f.eval()
    #         if hasattr(order, "eval"):
    #             order = order.eval()
    #         if not order.is_integer():
    #             continue
    #         order = int(round(order))
    #         if abs(order) <= self.order:
    #             ws.coupling_orders[freq, f2] = order
    #             ws.coupling_orders[f2, freq] = -order

    def _fill_carrier_matrix(self, ws):
        # TODO ddb : move all this over to new C verions
        values, is_changing = self._eval_parameters()
        modulator_fill(
            self,
            ws,
            ws.sim.carrier,
            ws.carrier.connections,
            values,
            ws.car_coupling_orders,
            self.mod_type,
        )

    def _fill_signal_matrix(self, ws):
        # TODO ddb : move all this over to new C verions
        values, is_changing = self._eval_parameters()
        modulator_fill(
            self,
            ws,
            ws.sim.signal,
            ws.signal.connections,
            values,
            ws.sig_coupling_orders,
            self.mod_type,
        )

    def _fill_quantum_matrix(self, ws):
        values, is_changing = self._eval_parameters()
        modulator_fill(
            self,
            ws,
            ws.sim.signal,
            ws.signal.connections,
            values,
            ws.sig_coupling_orders,
            self.mod_type,
            True,
        )
