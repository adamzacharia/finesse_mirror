"""
Computes the laser power in an interferometer output.
"""

from .general import Detector
import numpy as np


class Photodetector(Detector):
    """
    A class representing a photodetector which calculates the laser power
    and phase at an output.
    """
    def __init__(self, name, comp, port, is_input, freqs=None, phases=None):
        """
        Parameters
        ----------
        name : str
            Name of newly created :class:`.Photodetector` instance.

        comp : :class:`finesse.components.general.Connector`
            Source component to connect to.

        port : int
            Index of `comp` port to read from.

        is_input : bool
            Whether to read from the input or output at `port`.

        freqs : [float], optional
            List of mixer demodulation frequencies (in Hz).

        phases : list[float], optional
            List of mixer demodulation phases (in Hz).
        """
        Detector.__init__(self, name, comp, port, is_input)

        self.freqs = freqs
        self.phases = phases

    def get_output(self, sim):
        # TODO: implement correct hom index once they're in
        hom_idx = 0     # self._model.homs["{}{}".format(self.n, self.m)]
        z_tmp = 0
        # What did the original looping over fields do?
        for f_outer in sim.frequencies.values():
            for f_inner in sim.frequencies.values():
                if f_outer.f == f_inner.f:
                    outer = sim.out[sim.field(self._node, f_outer.index, hom_idx)]
                    inner = sim.out[sim.field(self._node, f_inner.index, hom_idx)]
                    z_tmp += outer * np.conj(inner)
            # TODO: Beam masks
        return z_tmp * self._model._EPSILON0_C / 2  # Watts
