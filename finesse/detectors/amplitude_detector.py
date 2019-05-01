"""
Single-frequency amplitude and phase detector.
"""

from .general import Detector
from ..frequency import Frequency, SourceFrequency
from ..utilities.misc import find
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

        f : float or :class:`.SourceFrequency` or :class:`.Frequency`,
            Frequency of light to detect (in Hz) or
            :class:`.SourceFrequency` or :class:`.Frequency` object.

        n : int, optional
            TEM mode number in the x-direction. Defaults to 0.

        m : int, optional
            TEM mode number in the y-direction. Defaults to 0.
        """
        Detector.__init__(self, name, node)

        self.f = f

        # TODO: do this check here or in parser?
        if n is None: n = 0
        if m is None: m = 0
        self.n = int(n)
        self.m = int(m)

    @property
    def f(self):
        """The detectable frequency of the amplitude detector.

        :getter: Returns the detectable frequency.
        :setter: Sets the detectable frequency.
        """
        return self.__f

    @f.setter
    def f(self, value):
        if isinstance(value, Frequency) or isinstance(value, SourceFrequency):
            self.__f = value.f
        else:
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
        #hom = 0     # self._model.homs["{}{}".format(self.n, self.m)]
        hom = 0
        if sim.is_modal:
            hom = find(self._model.homs, f"{self.n}{self.m}")
            if hom is None:
                raise ValueError("HOM index not found")
        for freq in sim.frequencies:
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
