"""Model optimisation."""

import abc
from functools import reduce
import numpy as np
from scipy.optimize import minimize
from .utilities.optimise import (
    BaseOptimiser,
    BaseOptimisationQuantity,
    LinearCostTarget,
)


class BaseModelOptimiser(BaseOptimiser, metaclass=abc.ABCMeta):
    """An abstract model optimiser.

    Parameters
    ----------
    model : :class:`.Model`
        The model to optimise.
    """

    def __init__(self, model, **kwargs):
        super().__init__(**kwargs)
        self.model = model


class BaseBoundModelOptimiser(BaseModelOptimiser, metaclass=abc.ABCMeta):
    """A model optimiser with support for bounded parameter values.

    Concrete classes should implement a `cost` function.

    Parameters
    ----------
    model : :class:`.Model`
        The model to optimise.
    """

    def _do_optimise(self, **kwargs):
        """Minimise difference between targets and corresponding parameter values by varying free \
        parameters.

        Other Parameters
        ----------------
        tol : float, optional
            Tolerance for termination.

        options : dict, optional
            Solver-specific options.
        """
        return minimize(
            self._do_cost,
            x0=list(self.x.values()),
            bounds=list(self.bounds.values()),
            **kwargs,
        )

    @property
    def bounds(self):
        """Variable bounds."""
        return {
            parameter: parameter.bounds
            for parameter in self.variables
            if isinstance(parameter, BoundedModelParameterVariable)
        }

    def _do_cost(self, values):
        # Update variables.
        self._update_variables(values)

        # Run callback.
        self._pre_cost(values)

        return self.cost(values)

    def _update_variables(self, values):
        for variable, value in zip(self.variables, values):
            variable.value = value

    @abc.abstractmethod
    def _pre_cost(self, values):
        """Hook run before computing cost function."""
        raise NotImplementedError


class IncoherentSumCostOptimiser(BaseOptimiser):
    def cost(self, values):
        """Compute the result of the cost function given the specified free parameter values."""
        # Least squares. Take the square root so optimiser tolerance doesn't need to be so small.
        return np.sqrt(sum([parameter.cost() ** 2 for parameter in self.targets]))


class ModelParameterQuantity(BaseOptimisationQuantity, metaclass=abc.ABCMeta):
    """Mixin providing accessors for model parameter values.

    Parameters
    ----------
    item : any
        The item that possesses the attribute.

    attribute : str or sequence
        An attribute of `item` as a string, such as "P" or "p1.o.q.w", or a sequence of strings such
        as `["p1", "o", "q", "w"]`.
    """

    def __init__(self, item, attribute, **kwargs):
        # TODO ssl: allow real model parameter objects to be passed too.
        self.item = item

        if isinstance(attribute, str):
            attribute = attribute.split(".")
        self.attributes = list(attribute)

        self.initial_value = self.value

        super().__init__(**kwargs)

    @property
    def value(self):
        value = self._nested_get([self.item] + self.attributes)

        if callable(value):
            value = value()

        try:
            value = value.value
        except AttributeError:
            pass

        return value

    @value.setter
    def value(self, value):
        setattr(
            self._nested_get([self.item] + self.attributes[:-1]),
            self.attributes[-1],
            value,
        )

    @staticmethod
    def _nested_get(attributes):
        return reduce(getattr, attributes)

    def __str__(self):
        return f"{self.item!s}.{'.'.join(self.attributes)}"


class LinearModelParameterTarget(ModelParameterQuantity, LinearCostTarget):
    """Model parameter target with linear cost function."""


class BoundedModelParameterVariable(ModelParameterQuantity):
    """A model parameter variable lying within an interval.

    Parameters
    ----------
    item : any
        The item that possesses the attribute.

    attribute : str or sequence
        An attribute of `item` as a string, such as "P" or "p1.o.q.w", or a sequence of strings such
        as `["p1", "o", "q", "w"]`.

    bounds : tuple or array like
        Two element tuple or other iterable defining the boundaries of the free parameter space to
        explore.
    """

    def __init__(self, bounds, **kwargs):
        self.bounds = bounds
        super().__init__(**kwargs)

    def __str__(self):
        return f"{super().__str__()}->{self.bounds}"
