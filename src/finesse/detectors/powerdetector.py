"""Computes the laser power in an interferometer output or the power from an electrical
signal."""

import logging

import numpy as np
from finesse.components.node import Node
from finesse.detectors import pdtypes
from finesse.detectors.compute import (
    pd1_DC_output,
    pd1_AC_output,
    pd2_DC_output,
    pd2_AC_output,
)
from finesse.detectors.compute.power import PD0Workspace, PD1Workspace, PD2Workspace
from finesse.detectors.general import MaskedDetector
from finesse.parameter import float_parameter, ParameterState, Parameter


LOGGER = logging.getLogger(__name__)


def check_is_fsig(ws, f: Parameter):
    if f.state == ParameterState.Symbolic:
        return f.value.owner is ws.sim.model.fsig
    else:
        return f.value is ws.sim.model.fsig.f.value


@float_parameter("f", "Frequency")
@float_parameter("phase", "Phase")
class PowerDetectorDemod1(MaskedDetector):
    """Represents a power detector with one RF demodulation. It calculates the RF beat
    power at a node in Watts of optical power.

    If no demodulation phase is specified then this detector outputs a
    complex value `I+1j*Q`.

    Parameters
    ----------
    name : str
        Name of newly created power detector.

    node : :class:`.Node`
        Node to read output from.

    f : float
        Demodulation frequency in Hz

    phase : float, optional
        Demodulation phase in degrees
    """

    def __init__(self, name: str, node: Node, f, phase=None, pdtype=None):
        self.pdtype = pdtypes.get_pdtype(pdtype)

        if f is None:
            raise ValueError("A demodulation frequency must be provided")

        if phase is not None:
            self.__mode = "mixer_real"
            dtype = np.float64
        else:
            self.__mode = "mixer_complex"
            dtype = np.complex128

        self._beats = None

        MaskedDetector.__init__(self, name, node, dtype=dtype, unit="W", label="Power")
        self.f = f
        self.phase = phase

    def _get_workspace(self, sim):
        ws = PD1Workspace(self, sim)

        ws.is_f_changing = self.f.is_changing
        ws.is_phase_changing = self.phase.is_changing

        if ws.is_phase_changing or self.phase.value is not None:
            # We might change from None to some actual value
            ws.output_real = True
            self._set_dtype(np.float64)
        else:
            # If no phase defined output complex power
            ws.output_real = False
            self._set_dtype(np.complex128)

        ws.dc_node_id = sim.carrier.node_id(self.node)
        if sim.signal:
            ws.ac_node_id = sim.signal.node_id(self.node)
            ws.is_audio_mixing = check_is_fsig(ws, self.f)
        else:
            if check_is_fsig(ws, self.f):
                raise Exception(
                    f"Powerdetector {self} is demodulating at the signal frequency, but fsig is set to None"
                )

        # Would there be any weird situation where AC and DC homs are different?
        ws.homs = ws.sim.model_data.homs_view
        ws.is_segmented = self.pdtype is not None

        if ws.is_segmented:
            if ws.has_mask:
                raise NotImplementedError()
            ws.K = pdtypes.construct_segment_beat_matrix(
                sim.model.mode_index_map, self.pdtype, sparse_output=True
            )

        if ws.is_audio_mixing:
            ws.set_output_fn(pd1_AC_output)
        else:
            ws.set_output_fn(pd1_DC_output)

        if not ws.is_f_changing and not ws.is_audio_mixing:
            # Sidebands beating together are known apriori if frequency bins are not
            # changing, or if this is just an audio mixer.
            # If frequency is fixed then we just precompute the beats
            ws.update_beats()

        return ws


@float_parameter("f1", "Frequency 1")
@float_parameter("phase1", "Phase 1")
@float_parameter("f2", "Frequency 2")
@float_parameter("phase2", "Phase 2")
class PowerDetectorDemod2(MaskedDetector):
    """Represents a power detector with two RF demodulation. It calculates the RF beat
    power at a node in Watts of optical power.

    If no demodulation phase is specified for the final demodulation
    this detector outputs a complex value `I+1j*Q` where I and Q are
    the in-phase and quadrature parts of the signal.

    Parameters
    ----------
    name : str
        Name of newly created power detector.

    node : :class:`.Node`
        Node to read output from.

    f1 : float
        First demodulation frequency in Hz

    phase1 : float
        First demodulation phase in degrees

    f2 : float
        Second demodulation frequency in Hz

    phase2 : float, optional
        Second demodulation phase in degrees
    """

    def __init__(self, name: str, node: Node, f1, phase1, f2, phase2=None, pdtype=None):
        self.pdtype = pdtypes.get_pdtype(pdtype)

        if phase2 is not None:
            self.__mode = "mixer_real"
            dtype = np.float64
        else:
            self.__mode = "mixer_complex"
            dtype = np.complex128

        self._beats = None

        MaskedDetector.__init__(self, name, node, dtype=dtype, unit="W", label="Power")
        self.f1 = f1
        self.phase1 = phase1
        self.f2 = f2
        self.phase2 = phase2

    def _get_workspace(self, sim):
        ws = PD2Workspace(self, sim)

        ws.is_f1_changing = self.f1.is_changing
        ws.is_phase1_changing = self.phase1.is_changing
        ws.is_f2_changing = self.f2.is_changing
        ws.is_phase2_changing = self.phase2.is_changing

        if ws.is_phase2_changing or self.phase2.value is not None:
            # We might change from None to some actual value
            ws.output_real = True
            self._set_dtype(np.float64)
        else:
            # If no phase defined output complex power
            ws.output_real = False
            self._set_dtype(np.complex128)

        ws.dc_node_id = sim.carrier.node_id(self.node)

        if sim.signal:
            ws.ac_node_id = sim.signal.node_id(self.node)
            if check_is_fsig(ws, self.f1):
                raise Exception(
                    f"pd2 {self.name} f1 cannot be an audio frequency, use f2 for audio demodulation"
                )
            ws.is_audio_mixing = check_is_fsig(ws, self.f2)

        # Would there be any weird situation where AC and DC homs are different?
        ws.homs = ws.sim.model_data.homs_view

        if ws.is_audio_mixing:
            ws.set_output_fn(pd2_AC_output)
        else:
            ws.set_output_fn(pd2_DC_output)

        # if not ws.is_f1_changing and not (ws.is_f2_changing and ws.is_audio_mixing):
        #     # Sidebands beating together are known apriori if frequency bins are not
        #     # changing, or if this is just an audio mixer.
        #     ws.update_parameter_values()
        #     # If frequency is fixed then we just precompute the beats
        #     ws.update_beats()

        return ws


class PowerDetector(MaskedDetector):
    """Represents a power detector with no RF demodulations. It calculates the DC laser
    power at a node in Watts of optical power.

    Parameters
    ----------
    name : str
        Name of newly created power detector.

    node : :class:`.Node`
        Node to read output from.
    """

    def __init__(self, name: str, node: Node, *, pdtype=None):
        MaskedDetector.__init__(
            self, name, node, dtype=np.float64, unit="W", label="Power"
        )
        self.pdtype = pdtypes.get_pdtype(pdtype)

    def _get_workspace(self, sim):
        return PD0Workspace(self, sim)
