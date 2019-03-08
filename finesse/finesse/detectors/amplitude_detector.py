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
    def __init__(self, name, node, f, n=0, m=0):
        """
        Constructs a new `AmplitudeDetector` instance with the
        specified properties.

        Parameters
        ----------
        name : str
            Name of newly created :class:`.AmplitudeDetector` instance.

        node : :class:`.Node`
            Node to read output from.

        f : float
            Frequency of light to detect (in Hz).

        n : int, optional
            TEM mode number in the x-direction. Defaults to 0.

        m : int, optional
            TEM mode number in the y-direction. Defaults to 0.
        """
        Detector.__init__(self, name, node)

        self.f = f
        self.n = n
        self.m = m

    @property
    def f(self):
        """Returns the detectable frequency of the amplitude detector.

        Returns
        -------
        float
            The detectable frequency.
        """
        return self.__f

    @f.setter
    def f(self, value):
        self.__f = float(value)

    def get_output(self, sim):
        """Computes the output of the amplitude detector.

        Parameters
        ----------
        sim : :class:`.Simulation`
            The simulation object to probe.

        Returns
        -------
        np.complex128
            The output of this `AmplitudeDetector`.
        """
        # TODO: implement correct hom index once they're in
        hom = 0     # self._model.homs["{}{}".format(self.n, self.m)]
        for freq in sim.frequencies.values():
            # TODO: There should really be a better way of getting a frequency
            # via value than this
            if sim.is_audio:
                f = freq.f.f
            else:
                f = freq.f
            if sim.is_audio:
                f += freq.order * sim.model.fsig
            if np.isclose(f, self.f, rtol=1e-1, atol=0):
                res = sim.out[sim.field(self._node, freq.index, hom)]
                if freq.order < 0:
                    res = res.conj()
                return np.sqrt(self._model._EPSILON0_C / 2) * res
        return 0
