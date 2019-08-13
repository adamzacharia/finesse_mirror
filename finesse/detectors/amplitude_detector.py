"""
Single-frequency amplitude and phase detector.
"""

import logging
import numbers

import numpy as np

from finesse.detectors.general import Detector

LOGGER = logging.getLogger(__name__)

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
        Detector.__init__(self, name, node, dtype=np.complex128)

        self.__fobj = None # actual frequency object that is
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
        self.__f = value

        if self.has_model:
            self._on_frequency_change()

    def _on_frequency_change(self):
        if isinstance(self.f, numbers.Number):
            self.__fobj = self._model.get_frequency_object(self.f)

            if self.__fobj is None:
                LOGGER.warning(f"AmplitudeDetector {self.name} is looking for a frequency {self.f}Hz"
                                " that is not in the simulation, returning 0")

    def get_output(self, model):
        """Computes the output of the amplitude detector.

        Parameters
        ----------
        model : :class:`.Model`

        Returns
        -------
        np.complex128
            The output of this `AmplitudeDetector`.
        """
        if self.__fobj is None: return 0

        if self.__fobj.is_audio:
            sim = model.signal_simulation
        else:
            sim = model.carrier_simulation

        hom = None
        if sim.is_modal:
            for i, (n, m) in enumerate(sim.homs):
                if self.n == n and self.m == m:
                    hom = i
                    break
            if hom is None:
                raise ValueError(f"HOM index not found for (n, m) = ({self.n}, {self.m})")
        else:
            hom = 0
        #hom = 0     # self._model.homs["{}{}".format(self.n, self.m)]
        freq = self.__fobj

        if freq is None:
            return 0
        else:
            res = sim.out[sim.field(self._node, freq.index, hom)]

            if sim.is_audio and freq.order < 0: res = res.conj()

            return np.sqrt(self._model._EPSILON0_C / 2) * res
