"""Bounded optimisation functions."""

import abc
from scipy.optimize import minimize
from .core import BaseOptimiser, BaseQuantity, AttributeQuantity


class BoundedOptimiser(BaseOptimiser, metaclass=abc.ABCMeta):
    """An optimiser with support for bounded variables.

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
            if isinstance(parameter, BoundedQuantity)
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


class BoundedQuantity(BaseQuantity):
    """A quantity with bounds."""

    def __init__(self, bounds, **kwargs):
        self.bounds = bounds
        super().__init__(**kwargs)

    def __str__(self):
        return f"{super().__str__()}->{self.bounds}"


class BoundedAttributeQuantity(AttributeQuantity, BoundedQuantity):
    """An attribute lying within an interval.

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
