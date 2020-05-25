"""
Single-frequency amplitude and phase detector.
"""

import logging

import numpy as np

from finesse.detectors.compute.power import ADWorkspace
from finesse.detectors.general import Detector
from finesse.element import model_parameter, Rebuild

LOGGER = logging.getLogger(__name__)


@model_parameter("f", None, Rebuild.Frequencies, units="Hz")
class AmplitudeDetector(Detector):
    """Represents an amplitude detector which calculates the amplitude and phase of light fields \
    at one frequency.

    Parameters
    ----------
    name : str
        Name of newly created detector.

    node : :class:`.Node`
        Node to read output from.

    f : float
        Frequency of light to detect (in Hz).

    n : int, optional
        TEM mode number in the x-direction. Defaults to 0.

    m : int, optional
        TEM mode number in the y-direction. Defaults to 0.
    """

    def __init__(self, name, node, f, n=None, m=None):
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

    def _get_workspace(self, sims):
        return ADWorkspace(self, sims)
