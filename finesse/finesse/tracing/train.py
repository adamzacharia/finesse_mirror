import abc
import copy

import numpy as np
from scipy.optimize import minimize

from ..model import Model

class Train:
    """Creates a new optical train.

    Parameters
    ----------
    model : :class:`.Model`
        The model to trace.

    Attributes
    ----------
    free_parameters : :class:`list`
        Sequence of :class:`.FreeParameter`
    target_parameters : :class:`list`
        Sequence of :class:`.TargetParameter`
    """
    def __init__(self, model):
        self.model = model
        self.free_parameters = []   # order is important!
        self.target_parameters = [] # order is important!

    def allow(self, *args, **kwargs):
        self.free_parameters.append(FreeParameter(*args, **kwargs))

    def target(self, *args, **kwargs):
        self.target_parameters.append(TargetParameter(*args, **kwargs))

    def _set_model_values(self, values):
        """Set specified parameter values in the model."""
        for parameter, value in zip(self.free_parameters, values):
            parameter.variable = value

    def _trace(self, update_values=None):
        """Trace system using specified values."""
        if update_values is not None:
            # Update model parameter values.
            self._set_model_values(update_values)

        # Trace.
        self.model.beam_trace()

    def _cost(self, values):
        # Compute beam parameters.
        self._trace(update_values=values)

        # Total cost.
        return sum([parameter.cost(self.model) for parameter in self.target_parameters])

    @property
    def _initial_target_values(self):
        # Compute beam parameters.
        self._trace()

        return [parameter.value for parameter in self.target_parameters]

    @property
    def _bounds(self):
        return [parameter.bounds for parameter in self.free_parameters]

    def solve(self):
        result = minimize(self._cost, self._initial_target_values, bounds=self._bounds)

        if result.success:
            # Trace once again.
            self._trace(update_values=result.x)
        else:
            raise Exception("unable to converge on solution: %s" % result.message)


class Parameter(metaclass=abc.ABCMeta):
    def __init__(self, variable):
        self.variable = variable


class FreeParameter(Parameter):
    def __init__(self, *args, bounds):
        super().__init__(*args)

        if len(bounds) != 2:
            raise ValueError("bounds must be single value or pair of values")

        self.bounds = bounds


class TargetParameter(Parameter):
    def __init__(self, *args, value):
        super().__init__(*args)

        self.target_value = value

    @property
    def value(self):
        if callable(self.variable):
            return self.variable()

        return self.variable

    def cost(self, model):
        return np.abs(self.value - self.target_value)
