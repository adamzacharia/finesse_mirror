"""
Single-frequency amplitude and phase detector.
"""

from .general import Detector
import numpy as np


class AmplitudeDetector(Detector):
    """
    A class representing an amplitude detector which calculates the amplitude
    and phase of light fields at one frequency.
    """
    def __init__(self, name, comp, port, is_input, f, n=0, m=0):
        """
        Parameters
        ----------
        name : str
            Name of newly created :class:`.AmplitudeDetector` instance.

        comp : :class:`finesse.components.general.Connector`
            Source component to connect to.

        port : int
            Index of `comp` port to read from.

        is_input : bool
            Whether to read from the input or output at `port`.

        f : float
            Frequency of light to detect (in Hz).

        n : int, optional
            TEM mode number in the x-direction. Defaults to 0.

        m : int, optional
            TEM mode number in the y-direction. Defaults to 0.
        """
        Detector.__init__(self, name, comp, port, is_input)

        self.f = f
        self.n = n
        self.m = m

    @property
    def f(self):
        return self.__f

    @f.setter
    def f(self, value):
        self.__f = float(value)

    def get_output(self, sim):
        # TODO: implement correct hom index once they're in
        hom_idx = 0     # self._model.homs["{}{}".format(self.n, self.m)]
        for freq in sim.frequencies.values():
            if freq.f == self.f:
                return (np.sqrt(self._model._EPSILON0_C / 2)
                        * sim.out[sim.field(self._node, freq.index, hom_idx)])
