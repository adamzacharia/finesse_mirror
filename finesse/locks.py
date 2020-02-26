"""Controlling the interferometer via error signals."""

import logging

import numpy as np

import finesse.detectors as detectors
from finesse.element import ModelElement

LOGGER = logging.getLogger(__name__)


class Lock(ModelElement):
    """A simple lock which computes and applies the feedback to a given
    parameter using an error signal."""

    def __init__(self, name, errsig, feedback_to, gain, accuracy, additive_fb=False):
        super().__init__(name)

        self.__from_detector = isinstance(errsig, detectors.Detector)
        self.__errsig = errsig
        self.__feedback_to = feedback_to
        self.__feedback_to.parameter.is_tunable = True
        self.__gain = gain
        self.__accuracy = accuracy
        self.__is_locked = False
        # TODO (sjr) initialise feedback signal to None, then set it
        #            to np.zeros with shape equal to that of out_shapes
        self._signal = 0

        self.__additive = additive_fb

        self.__carrier = None
        self.__signal = None

    @property
    def locked(self):
        return self.__is_locked

    @property
    def error_signal(self):
        if self.__from_detector:
            output = self.__errsig.get_output(self.__carrier, self.__signal)
            if self.__errsig.dtype == np.complex128:
                return output.real

            return output

        return self.__errsig

    @property
    def feedback_param(self):
        return self.__feedback_to

    @property
    def gain(self):
        return self.__gain

    @property
    def accuracy(self):
        return self.__accuracy

    def reset(self):
        self.__is_locked = False

    def set_sim_handles(self, DC, AC):
        self.__carrier = DC
        self.__signal = AC

    def run(self, index):
        """Executes a single step of the locking loop for this Lock,
        at the specified `index` (can be multi-dimensional) of the axis sweep.
        """
        if self.locked:
            return

        LOGGER.info("Running lock %s for index %s", self.name, index)

        errsig_value = self.error_signal
        # compute the feedback signal
        # TODO (sjr) index will need to be used to do something like
        #            self._signal[index] += self.gain * errsig.value
        #            here when _signal is an array
        self._signal += self.gain * errsig_value
        LOGGER.debug("\t-> computed feedback signal = %g", self._signal)

        # now set the feedback target parameter to the feedback signal
        if self.__additive:
            self.__feedback_to.parameter.value += self._signal
        else:
            self.__feedback_to.parameter.value = self._signal

        self.__is_locked = abs(errsig_value) < self.accuracy
        if self.__is_locked:
            LOGGER.info("Lock %s successfully completed!", self.name)
