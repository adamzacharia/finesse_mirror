"""
Optimiser for geometric properties of optical components in a model.
"""

import abc

import numpy as np
from scipy.optimize import minimize

class Train(object):
    """A class for optimising arbitrary geometric properties
    of a :class:`.Model` instance via beam tracing calls.

    Attributes
    ----------
    free_parameters : :class:`list`
        Sequence of :class:`.FreeParameter`
    target_parameters : :class:`list`
        Sequence of :class:`.TargetParameter`
    """
    def __init__(self, model):
        """Creates a new Train using the speficied model.

        Parameters
        ----------
        model : :class:`.Model`
            The model to trace.
        """
        self.model = model
        self.free_parameters = []   # order is important!
        self.target_parameters = [] # order is important!

    def allow(self, param, attr, bounds):
        self.free_parameters.append(FreeParameter(param, attr, bounds))

    def target(self, param, value, tol=None):
        self.target_parameters.append(TargetParameter(param, value, tol))

    def _set_model_values(self, values):
        """Set specified parameter values in the model."""
        for parameter, value in zip(self.free_parameters, values):
            print(f"Setting {parameter.param[0]}.{parameter.param[1]} to {value}")
            setattr(parameter.param[0], parameter.param[1], value)

    def _trace(self, update_values=None):
        """Trace system using specified values."""
        if update_values is not None:
            # Update model parameter values.
            self._set_model_values(update_values)

        self.model.beam_trace()

    def _cost(self, values):
        # Compute beam parameters.
        self._trace(update_values=values)

        # Total cost.
        return sum([parameter.cost() for parameter in self.target_parameters])

    @property
    def _initial_target_values(self):
        # Compute beam parameters.
        self._trace()

        return [parameter.value for parameter in self.target_parameters]

    @property
    def _bounds(self):
        return [parameter.bounds for parameter in self.free_parameters]

    def solve(self):
        result = minimize(self._cost, self._initial_target_values, bounds=self._bounds,
                          tol=self.target_parameters[0].tolerance)

        if result.success:
            self._trace(update_values=result.x)
        else:
            raise Exception("unable to converge on solution: %s" % result.message)

        return result.x


class FreeParameter(object):
    def __init__(self, param, attr, bounds):
        self.param = [param, attr]
        self.bounds = bounds

class TargetParameter(object):
    def __init__(self, param, target, tol=None):
        self.variable = param
        self.target_value = target
        self.tolerance = tol

    @property
    def value(self):
        if callable(self.variable):
            return self.variable()
        return self.variable

    def cost(self):
        print(f"calling cost method of target parameter: {self.variable}")
        print(f"\tvalue = {self.value}")
        print(f"\ttarget = {self.target_value}")
        return np.abs(self.value - self.target_value)
