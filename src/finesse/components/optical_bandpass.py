import logging

import numpy as np

from finesse.components.modal.lens import LensWorkspace
from finesse.components.general import Connector, InteractionType
from finesse.components.node import NodeDirection, NodeType
from finesse.parameter import model_parameter, Rebuild
from finesse.utilities import refractive_index
from finesse.components.modal.workspace import KnmConnectorWorkspace


class OBPFWorkspace(KnmConnectorWorkspace):
    def __init__(self, owner, sim, refill):
        super().__init__(owner, sim, refill, refill)

        
@model_parameter(
    "fc",
    "Central frequency",
    0,
    Rebuild.PlaneWave,
    units="Hz"
)
@model_parameter(
    "bandwidth",
    "Bandpass bandwidth",
    1000,
    Rebuild.PlaneWave,
    units="Hz"
)
class OpticalBandpassFilter(Connector):
    """An idealised optical bandpass filter that will transmit an optical frequency around
    some central frequency with a 3dB bandwidth.

    Parameters
    ----------
    name : str
        Name of element
    fc : float, symbol
        Central frequency
    bandwidth : float, symbol
        Filter 3dB bandwidth
    """

    def __init__(self, name, fc=0, bandwidth=1000):
        super().__init__(name)

        self.fc = fc
        self.bandwidth = bandwidth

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
        
    def _fill_optical_matrix(self, ws, matrix, connections):
        B = 2*np.pi*ws.values.bandwidth
        for freq in matrix.optical_frequencies.frequencies:
            H = 1/ (1 + 1j*(2*np.pi*abs(freq.f-ws.values.fc))/B)
            if connections.P1i_P2o_idx >= 0:
                with matrix.component_edge_fill3(
                    ws.owner_id, connections.P1i_P2o_idx, freq.index, freq.index,
                ) as mat:
                    mat[:] = H * ws.K12.data
                    
            if connections.P2i_P1o_idx >= 0:
                with matrix.component_edge_fill3(
                    ws.owner_id, connections.P2i_P1o_idx, freq.index, freq.index,
                ) as mat:
                    mat[:] = H * ws.K21.data

    def _fill_carrier(self, ws):
        self._fill_optical_matrix(ws, ws.sim.carrier, ws.carrier.connections)

    def _fill_signal(self, ws):
        self._fill_optical_matrix(ws, ws.sim.signal, ws.signal.connections)

    def _get_workspace(self, sim):
        from finesse.simulations.basematrix import CarrierSignalMatrixSimulation

        if isinstance(sim, CarrierSignalMatrixSimulation):
            _, is_changing = self._eval_parameters()
            refill = (
                sim.is_component_in_mismatch_couplings(self)
                or len(is_changing)
                or sim.carrier.any_frequencies_changing
                or (sim.signal.any_frequencies_changing if sim.signal else False)
        )

            ws = OBPFWorkspace(self, sim, refill)
            # This assumes that nr1/nr2 cannot change during a simulation
            ws.nr1 = refractive_index(self.p1)
            ws.nr2 = refractive_index(self.p2)
            # TODO ddb refractive index should be equal on
            # both sides of the lens as we are using the thin
            # lens approximation
            assert ws.nr1 == ws.nr2

            ws.carrier.set_fill_function(self._fill_carrier)
            ws.signal.set_fill_function(self._fill_signal)

            if sim.is_modal:
                # Set the coupling matrix information
                # ABCDs are same in each direction
                ws.set_knm_info(
                    "P1i_P2o",
                    nr_from=ws.nr1,
                    nr_to=ws.nr2,
                    is_transmission=True,
                )
                # TODO nr reversed here for now until it's forced to be same on both sides
                ws.set_knm_info(
                    "P2i_P1o",
                    nr_from=ws.nr2,
                    nr_to=ws.nr1,
                    is_transmission=True,
                )

            return ws
        else:
            raise Exception(f"Optical bandpass filter does not handle a simulation of type {sim}")