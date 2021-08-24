"""Collection of Actions that deal linear time invariant (LTI) modelling tasks."""

from ...solutions import BaseSolution
from .base import Action, convert_str_to_parameter
import numpy as np
import logging
from ...simulations import CarrierSignalMatrixSimulation


LOGGER = logging.getLogger(__name__)


class OptimizeSolution(BaseSolution):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.iters = 0
        self.results = None
        self.solution = None


class Optimize(Action):
    """An action that will optimize the value of `parameter` to either maximize or
    minimize the output of `detector`. Extra keyword arguments are passed on to
    `scipy.optimize.minimize`.

    Parameters
    ----------
    detector : str
        The name of the detector output to maximize / minimize.

    parameter : :class:`~.Parameter` or str
        The parameter or name of the parameter to optimize.

    bounds : list, optional
        A pair of (lower, upper) bounds on the parameter value.

    offset : float, optional
        An offset applied to the detector output when optimizing, defaults to 0.

    kind : str, optional
        Either 'max' for maximization or 'min' for minimization, defaults to 'max'.

    max_iterations : int, optional
        Maximum number of solver iterations, defaults to 10000.

    accuracy : float, optional
        Tolerance to stop optimizing at, defaults to None.

    name : str, optional
        The name of this action, defaults to 'maximize'.
    """

    def __init__(
        self,
        detector,
        parameter,
        bounds=None,
        offset=0,
        kind="max",
        max_iterations=10000,
        accuracy=None,
        name="maximize",
        **kwargs,
    ):
        super().__init__(name)
        self.detector = detector
        self.parameter = parameter
        self.bounds = bounds
        self.offset = offset
        self.kind = kind
        self.max_iterations = max_iterations
        self.accuracy = accuracy
        self.kwargs = kwargs

    def _do(self, state):
        from scipy.optimize import minimize

        if state.sim is None:
            raise Exception("Simulation has not been built")
        if not isinstance(state.sim, CarrierSignalMatrixSimulation):
            raise NotImplementedError()

        out_wss = set(  # workspaces can be in both lists
            (*state.sim.readout_workspaces, *state.sim.detector_workspaces)
        )

        dws = None
        for ws in out_wss:
            if ws.oinfo.name == self.detector:
                dws = ws
                break

        param = convert_str_to_parameter(state.model, self.parameter)

        sol = OptimizeSolution(self.name)
        sol.iters = 0
        sol.results = np.zeros(self.max_iterations + 1)
        sol.results[0] = param.value

        if self.kind == "max":

            def func(x):
                param.value = x[0]
                state.sim.run_carrier()
                return 1 / np.abs(np.abs(dws.get_output()) + self.offset)

        else:

            def func(x):
                param.value = x[0]
                state.sim.run_carrier()
                return np.abs(np.abs(dws.get_output()) - self.offset)

        def callback(xk):
            sol.iters += 1
            sol.results[sol.iters] = xk[0]

        res = minimize(
            func,
            np.array([param.value]),
            tol=self.accuracy,
            bounds=[self.bounds] if self.bounds else None,
            options={"maxiter": self.max_iterations},
            callback=callback,
            **self.kwargs,
        )
        if self.offset == 0:
            print(
                f"Optimized {self.detector} to {res.fun:.6g} at {self.parameter} = {res.x[0]:.6g}"
            )
        else:
            print(
                f"Optimized {self.detector} to {self.offset:g}{res.fun:+.6g} at {self.parameter} = {res.x[0]:.6g}"
            )
        sol.solution = res
        return sol

    def _requests(self, model, memo, first=True):
        memo["changing_parameters"].append(self.parameter)


class Minimize(Optimize):
    """An action that will optimize the value of `parameter` to minimize the output of
    `detector`. Extra keyword arguments are passed on to `scipy.optimize.minimize`.

    Parameters
    ----------
    detector : str
        The name of the detector output to minimize.

    parameter : :class:`~.Parameter` or str
        The parameter or name of the parameter to optimize.

    bounds : list, optional
        A pair of (lower, upper) bounds on the parameter value.

    offset : float, optional
        An offset applied to the detector output when optimizing, defaults to 0.

    max_iterations : int, optional
        Maximum number of solver iterations, defaults to 10000.

    accuracy : float, optional
        Tolerance to stop optimizing at, defaults to None.

    name : str, optional
        The name of this action, defaults to 'minimize'.
    """

    def __init__(self, detector, parameter, *args, **kwargs):
        super().__init__(detector, parameter, *args, kind="min", **kwargs)


class Maximize(Optimize):
    """An action that will optimize the value of `parameter` to maximize the output of
    `detector`. Extra keyword arguments are passed on to `scipy.optimize.minimize`.

    Parameters
    ----------
    detector : str
        The name of the detector output to maximize.

    parameter : :class:`~.Parameter` or str
        The parameter or name of the parameter to optimize.

    bounds : list, optional
        A pair of (lower, upper) bounds on the parameter value.

    offset : float, optional
        An offset applied to the detector output when optimizing, defaults to 0.

    max_iterations : int, optional
        Maximum number of solver iterations, defaults to 10000.

    accuracy : float, optional
        Tolerance to stop optimizing at, defaults to None.

    name : str, optional
        The name of this action, defaults to 'maximize'.
    """

    def __init__(self, detector, parameter, *args, **kwargs):
        super().__init__(detector, parameter, *args, kind="max", **kwargs)
