"""AC analyses"""

import abc
import logging

import numpy as np

from finesse import _CONFIG

from finesse.solutions import ArraySolution
from finesse.exceptions import ParameterLocked
from finesse.analysis.base import BaseAnalysis
from finesse.element import Parameter
import finesse.analysis.actions as ac

LOGGER = logging.getLogger(__name__)


def noxaxis(model):
    analysis = ac.StepParam()
    return analysis.run(model).get(analysis.name)


def xaxis(
    param: Parameter,
    start: float,
    stop: float,
    steps: int,
    mode: str = "lin",
    offset: bool = False,
):
    """Runs a model to scan a parameter between two points for a number of steps.

    The model that is run is retrieved from the parameter reference.

    This should provide an equivalent to the xaxis command in Finesse v2.

    Parameters
    ----------
    param : :class:`.ModelParameter`
        Parameter of component to scan.
    start, stop : float
        Start and end values of the scan.
    steps : int
        Number of steps between start and end.
    mode : str
        'lin' or 'log' for linear or logarithmic step sizes.
    offset : float, optional
        Offset to scanned values. For a given xaxis point, `param` will be set to `x[i] + offset`.
    """
    analysis = ac.Xaxis(
        f"{param.owner.name}.{param.name}", start, stop, steps, mode=mode, offset=offset
    )
    return analysis.run(param.owner._model).get(analysis.name)


def x2axis(
    param1,
    start1,
    stop1,
    steps1,
    param2,
    start2,
    stop2,
    steps2,
    mode1="lin",
    mode2="lin",
    offset1=0,
    offset2=0,
    **kwargs,
):
    """Runs a model to scan a parameter between two points for a number of steps.
    The model that is run is retrieved from the parameter reference.

    This should provide an equivalent to the x2axis command in Finesse v2.

    Parameters
    ----------
    param1, param2 : :class:`.ModelParameter`
        Parameter of component to scan.
    start1, stop1, start2, stop2 : float
        Start and end values of the scan.
    steps1, steps2 : int
        Number of steps between start and end.
    mode1, mode2 : str
        'lin' or 'log' for linear or logarithmic step sizes for axis 1 and 2.
    offset1, offset2 : float, optional
        Offsets to scanned values. For a given xaxis point, `param` will be set to `x[i] + offset`.

    Notes
    -----
    `param2` is in the inner loop and `param1` in the outer loop.
    """
    if param1.owner._model is not param2.owner._model:
        raise ValueError(
            f"Parameters {param1} and {param2}, are from different models."
        )

    analysis = ac.X2axis(
        f"{param1.owner.name}.{param1.name}",
        start1,
        stop1,
        steps1,
        f"{param2.owner.name}.{param2.name}",
        start2,
        stop2,
        steps2,
        mode1=mode1,
        offset1=offset1,
        mode2=mode2,
        offset2=offset2,
    )

    return analysis.run(param1.owner._model).get(analysis.name)


def x3axis(
    param1,
    start1,
    stop1,
    steps1,
    param2,
    start2,
    stop2,
    steps2,
    param3,
    start3,
    stop3,
    steps3,
    mode1="lin",
    mode2="lin",
    mode3="lin",
    offset1=0,
    offset2=0,
    offset3=0,
    **kwargs,
):
    """Runs a model to scan a parameter between two points for a number of steps.
    The model that is run is retrieved from the parameter reference.

    This should provide an equivalent to the x3axis command in Finesse v2.

    Parameters
    ----------
    param1, param2, param3 : :class:`.ModelParameter`
        Parameter of component to scan.
    start1, stop1, start2, stop2, start3, stop3 : float
        Start and end values of the scan.
    steps1, steps2, steps3 : int
        Number of steps between start and end.
    mode1, mode2, mode3 : str
        'lin' or 'log' for linear or logarithmic step sizes for each axis.
    offset1, offset2, offset3 : float, optional
        Offsets to scanned values. For a given xaxis point, `param` will be set to `x[i] + offset`.

    Notes
    -----
    `param3` is in the inner loop and `param1` in the outer loop.
    """
    if (param1.owner._model is not param2.owner._model) is not param3.owner._model:
        raise ValueError(
            f"Parameters {param1}, {param2}, and {param3}, are not from the same models."
        )
    analysis = ac.X3axis(
        f"{param1.owner.name}.{param1.name}",
        start1,
        stop1,
        steps1,
        f"{param2.owner.name}.{param2.name}",
        start2,
        stop2,
        steps2,
        f"{param3.owner.name}.{param3.name}",
        start3,
        stop3,
        steps3,
        mode1=mode1,
        offset1=offset1,
        mode2=mode2,
        offset2=offset2,
        mode3=mode3,
        offset3=offset3,
    )

    return analysis.run(param1.owner._model).get(analysis.name)
