"""
Signal-type electrical component for producing signal inputs.
"""

import numpy as np

from finesse.components.general import Connector
from finesse.element import model_parameter, Rebuild
from finesse.components.matrixfill import ConnectorWorkspace


class SignalWorkspace(ConnectorWorkspace):
    pass


@model_parameter("amplitude", 1, Rebuild.NA, units="V")
@model_parameter("phase", 0, Rebuild.NA, units="degrees")
class SignalGenerator(Connector):
    """Represents a signal generator which produces a signal with a given amplitude and phase.

    Parameters
    ----------
    name : str
        Name of newly created signal generator.

    node : .class:`finesse.components.node.Node`
        A node to inject a signal into.

    amplitude : float, optional
        Amplitude of the signal in volts.

    phase : float, optional
        Phase-offset of the signal from the default in degrees, defaults to zero.
    """

    def __init__(self, name, node, amplitude=1, phase=0):
        Connector.__init__(self, name)

        self._add_port("port", node.type)
        self.port._add_node("o", None, node)

        self.amplitude = amplitude
        self.phase = phase

    @property
    def node(self):
        """The node the signal generator injects into.

        :getter: Returns the node the signal generator injects into.
        """
        return self.port.o

    @property
    def f(self):
        return self._model.fsig.f

    def _get_workspace(self, sim):
        if sim.is_audio:
            ws = SignalWorkspace(self, sim, True)
            ws.set_fill_rhs_fn(self._fill_rhs)
            return ws
        else:
            return None

    def _fill_rhs(self, ws):
        amplitude = ws.values.amplitude
        phase = ws.values.phase

        A = amplitude * np.exp(1j * phase * np.pi / 180)
        ws.sim.M().set_rhs(ws.sim.field(self.port.o), A)
