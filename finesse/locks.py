"""Controlling an interferometer via error signals."""

import logging

import numpy as np

import finesse.detectors as detectors
from finesse.element import ModelElement

LOGGER = logging.getLogger(__name__)


class Lock(ModelElement):
    """A simple lock which computes and applies the feedback to a given
    parameter using an error signal."""

    def __init__(
        self,
        name,
        errsig,
        feedback_to,
        gain,
        accuracy,
        additive_fb=False,
        initial_only=False,
    ):
        """Constructs a new Lock instance.

        Parameters
        ----------
        name : str
            Unique name of the lock.

        errsig : Any
            An error signal parameter or an object capable of producing
            a real-type error signal. This is typically a demodulated
            :class:`finesse.detectors.PowerDetector` instance (or the name
            of the instance).

        feedback_to : :class:`finesse.element.Parameter`
            A parameter of the model to apply the locks' feedback signal to.

        gain : float
            Control loop gain.

        accuracy : float
            Threshold to decide whether the loop is locked.

        additive_fb : bool, optional
            Adds the feedback signal to the initially set value of the `feedback_to`
            parameter. Defaults to false.

        initial_only : bool, optional
            The lock stops after the first data point so that only the initial lock
            is found and the rest is computed without locking. Defaults to false.
        """
        super().__init__(name)

        if isinstance(errsig, str):
            errsig = self._model.elements[errsig]

        self.__from_detector = isinstance(errsig, detectors.Detector)
        self.__errsig = errsig

        self.__feedback_to = feedback_to
        self.__feedback_to.is_tunable = True
        if additive_fb:
            self.__initial_fb = self.__feedback_to.value
        else:
            self.__initial_fb = 0

        self.__gain = gain
        self.__accuracy = accuracy
        self.__is_locked = False
        self.__initial_only = initial_only

        self._signal = 0

        self.__carrier = None
        self.__signal = None

    @property
    def locked(self):
        """Flag indicating whether this is locked."""
        return self.__is_locked

    @property
    def initial_only(self):
        """Flag for determining if this lock should only run for the
        first data point of a simulation."""
        return self.__initial_only

    @property
    def error_signal(self):
        """The error signal of the lock. If this lock was initialised with
        a detector as the error signal source, then this calls the `get_output`
        method of that detector and returns the real part as the error signal.
        """
        if self.__from_detector:
            output = self.__errsig.get_output(self.__carrier, self.__signal)
            if self.__errsig.dtype == np.complex128:
                return output.real

            return output

        return self.__errsig

    @property
    def feedback_signal(self):
        """The feedback signal computed by the lock. This value will change
        every time :meth:`Lock.run` is called assuming that the lock is not
        locked.
        """
        return self._signal

    @property
    def feedback_param(self):
        """A handle to the parameter which the feedback signal is applied to."""
        return self.__feedback_to

    @property
    def gain(self):
        return self.__gain

    @property
    def accuracy(self):
        return self.__accuracy

    def reset(self):
        """Resets the lock, setting the :attr:`Lock.locked` flag to false."""
        self.__is_locked = False

    def set_sim_handles(self, DC, AC):
        """Sets handles to the carrier and signal simulations."""
        raise NotImplemented(
            "This should not be storing direct references to the simulation objects"
        )
        # self.__carrier = DC
        # self.__signal = AC

    def run(self, index, lock_index):
        """Executes a single step of the locking loop for this Lock.

        Parameters
        ----------
        index : tuple
            The index of the simulation axis / axes scan(s). If any values
            in `indices` are non-zero and :attr:`Lock.initial_only` is
            true, then this method returns immediately and does nothing.

        lock_index : int
            Iteration counter for the lock loop.
        """
        if self.locked or (self.initial_only and any(index)):
            return

        LOGGER.info("Running lock %s at index %s", self.name, index)

        errsig_value = self.error_signal
        # compute the feedback signal
        self._signal += self.gain * errsig_value
        LOGGER.debug("\t-> computed feedback signal = %g", self._signal)

        # now set the feedback target parameter to the feedback signal
        self.__feedback_to.value = self.__initial_fb + self._signal

        self.__is_locked = abs(errsig_value) < self.accuracy
        if self.__is_locked:
            LOGGER.info(
                "Lock %s successfully completed in %d steps!", self.name, lock_index
            )
