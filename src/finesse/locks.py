"""Controlling an interferometer via error signals."""

import logging

import finesse.detectors as detectors
from finesse.element import ModelElement

LOGGER = logging.getLogger(__name__)


class Lock(ModelElement):
    """A simple lock which computes and applies the feedback to a given parameter using an error \
    signal.

    Parameters
    ----------
    name : str
        Name of newly created lock.

    errsig : Any
        An error signal parameter or an object capable of producing a real-type error signal. This
        is typically a demodulated :class:`finesse.detectors.PowerDetector` instance (or the name of
        the instance).

    feedback_to : :class:`finesse.element.Parameter`
        A parameter of the model to apply the locks' feedback signal to.

    gain : float
        Control loop gain.

    accuracy : float
        Threshold to decide whether the loop is locked.

    additive_fb : bool, optional
        Adds the feedback signal to the initially set value of the `feedback_to` parameter. Defaults
        to false.

    initial_only : bool, optional
        The lock stops after the first data point so that only the initial lock is found and the
        rest is computed without locking. Defaults to false.
    """

    def __init__(self, name, errsig, feedback_to, gain, accuracy):
        super().__init__(name)

        self.__errsig = errsig
        self.__feedback_to = feedback_to
        self.__gain = gain
        self.__accuracy = accuracy

    def _on_add(self, model):
        if isinstance(self.__errsig, str):
            self.__errsig = self._model.elements[self.__errsig]
        self.__from_detector = isinstance(self.__errsig, detectors.Detector)

    @property
    def initial_only(self):
        """Flag for determining if this lock should only run for the
        first data point of a simulation."""
        return self.__initial_only

    @property
    def error_signal(self):
        """The error signal of the lock.
        """
        return self.__errsig

    @property
    def feedback(self):
        """A handle to the parameter which the feedback signal is applied to."""
        return self.__feedback_to

    @property
    def gain(self):
        return self.__gain

    @gain.setter
    def gain(self, value):
        self.__gain = float(value)

    @property
    def accuracy(self):
        return self.__accuracy

    @accuracy.setter
    def accuracy(self, value):
        self.__accuracy = float(value)
