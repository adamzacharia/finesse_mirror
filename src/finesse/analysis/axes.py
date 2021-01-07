"""AC analyses"""

import logging

from finesse.parameter import Parameter
import finesse.analysis.actions as ac

LOGGER = logging.getLogger(__name__)


def noxaxis(model):
    analysis = ac.StepParamND("noxaxis")
    return analysis.run(model).get(analysis.name)


def xaxis(
    param: Parameter,
    mode: str,
    start: float,
    stop: float,
    steps: int,
    offset: bool = False,
):
    """Runs a model to scan a parameter between two points for a number of steps.

    The model that is run is retrieved from the parameter reference.

    This should provide an equivalent to the xaxis command in Finesse v2.

    Parameters
    ----------
    param : :class:`.Parameter`
        Parameter of component to scan.
    mode : str
        'lin' or 'log' for linear or logarithmic step sizes.
    start, stop : float
        Start and end values of the scan.
    steps : int
        Number of steps between start and end.
    offset : float, optional
        Offset to scanned values. For a given xaxis point, `param` will be set to `x[i] + offset`.
    """
    analysis = ac.Xaxis(
        f"{param.owner.name}.{param.name}", mode, start, stop, steps, offset=offset
    )
    return analysis.run(param.owner._model, reset_params=True).get(analysis.name)


def x2axis(
    param1,
    mode1,
    start1,
    stop1,
    steps1,
    param2,
    mode2,
    start2,
    stop2,
    steps2,
    offset1=0,
    offset2=0,
    **kwargs,
):
    """Runs a model to scan a parameter between two points for a number of steps.
    The model that is run is retrieved from the parameter reference.

    This should provide an equivalent to the x2axis command in Finesse v2.

    Parameters
    ----------
    param1, param2 : :class:`.Parameter`
        Parameter of component to scan.
    mode1, mode2 : str
        'lin' or 'log' for linear or logarithmic step sizes for axis 1 and 2.
    start1, stop1, start2, stop2 : float
        Start and end values of the scan.
    steps1, steps2 : int
        Number of steps between start and end.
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
        mode1,
        start1,
        stop1,
        steps1,
        f"{param2.owner.name}.{param2.name}",
        mode2,
        start2,
        stop2,
        steps2,
        offset1=offset1,
        offset2=offset2,
    )

    return analysis.run(param1.owner._model, reset_params=True).get(analysis.name)


def x3axis(
    param1,
    mode1,
    start1,
    stop1,
    steps1,
    param2,
    mode2,
    start2,
    stop2,
    steps2,
    param3,
    mode3,
    start3,
    stop3,
    steps3,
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
    param1, param2, param3 : :class:`.Parameter`
        Parameter of component to scan.
    mode1, mode2, mode3 : str
        'lin' or 'log' for linear or logarithmic step sizes for each axis.
    start1, stop1, start2, stop2, start3, stop3 : float
        Start and end values of the scan.
    steps1, steps2, steps3 : int
        Number of steps between start and end.
    offset1, offset2, offset3 : float, optional
        Offsets to scanned values. For a given xaxis point, `param` will be set to `x[i] + offset`.

    Notes
    -----
    `param3` is in the inner loop and `param1` in the outer loop.
    """
    model = param1.owner._model
    if any(param.owner._model is not model for param in (param1, param2, param3)):
        raise ValueError(
            f"Parameters {param1}, {param2}, and {param3}, are not from the same models."
        )
    analysis = ac.X3axis(
        f"{param1.owner.name}.{param1.name}",
        mode1,
        start1,
        stop1,
        steps1,
        f"{param2.owner.name}.{param2.name}",
        mode2,
        start2,
        stop2,
        steps2,
        f"{param3.owner.name}.{param3.name}",
        mode3,
        start3,
        stop3,
        steps3,
        offset1=offset1,
        offset2=offset2,
        offset3=offset3,
    )

    return analysis.run(param1.owner._model, reset_params=True).get(analysis.name)
