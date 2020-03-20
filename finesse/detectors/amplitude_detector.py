"""
Single-frequency amplitude and phase detector.
"""

import logging

import numpy as np

from finesse.detectors.compute import ad_output
from finesse.detectors.general import Detector
from finesse.element import model_parameter, Rebuild

LOGGER = logging.getLogger(__name__)


@model_parameter("f", None, Rebuild.Frequencies, units="Hz")
class AmplitudeDetector(Detector):
    """
    A class representing an amplitude detector which calculates the amplitude
    and phase of light fields at one frequency.
    """

    def __init__(self, name, node, f, n=None, m=None):
        """
        Constructs a new `AmplitudeDetector` instance with the
        specified properties.

        Parameters
        ----------
        name : str
            Unique name of newly created detector instance.

        node : :class:`.Node`
            Node to read output from.

        f : float
            Frequency of light to detect (in Hz).

        n : int, optional
            TEM mode number in the x-direction. Defaults to 0.

        m : int, optional
            TEM mode number in the y-direction. Defaults to 0.
        """
        Detector.__init__(self, name, node, dtype=np.complex128, label="Amplitude")

        self.f = f

        if n is not None:
            if n < 0:
                raise ValueError(
                    "Argument n of amplitude detector must be "
                    "positive integer or None."
                )

            if self.has_model:
                max_n = np.max(self._model.homs[:, 0])
                if n > max_n:
                    LOGGER.error(
                        f"Mode index n = {n} is larger than the maximum "
                        f"modelled mode index nmax = {max_n}"
                    )

        if m is not None:
            if m < 0:
                raise ValueError(
                    "Argument m of amplitude detector must be "
                    "a positive integer or None."
                )

            if self.has_model:
                max_m = np.max(self._model.homs[:, 1])
                if m > max_m:
                    LOGGER.error(
                        f"Mode index m = {m} is larger than the maximum "
                        f"modelled mode index nmax = {max_m}"
                    )

        self.__n = n
        self.__m = m

    @property
    def n(self):
        return self.__n

    @property
    def m(self):
        return self.__m

    def get_output(self, DC, AC):
        """Computes the output of the amplitude detector.

        Parameters
        ----------
        DC : :class:`.BaseSimulation`
            The DC simulation handle.

        AC : :class:`.BaseSimulation`
            The AC simulation handle.

        Returns
        -------
        out : np.complex128
            The complex field value at this amplitude detector.
        """
        fv = float(self.f)
        freq = DC.frequency_map.get(fv, None)
        sim = DC

        if freq is None and AC is not None:
            freq = AC.frequency_map.get(fv, None)
            sim = AC

        if freq is None:
            LOGGER.warning(
                f"AmplitudeDetector {self.name} is looking for a frequency {self.f}Hz"
                " that is not being modelled, returning None"
            )
            return None

        node_id = sim.node_id(self._node)
        n = -1 if self.n is None else self.n
        m = -1 if self.m is None else self.m
        return ad_output(sim, node_id, sim.homs_view, freq, n, m, self.mask)
