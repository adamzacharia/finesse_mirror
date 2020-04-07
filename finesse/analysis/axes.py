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
    return ac.Noxaxis().run(model).get("/noxaxis")


def xaxis(
    param: Parameter,
    start: float,
    stop: float,
    steps: int,
    mode: str = "lin",
    offset: bool = False,
):
    return (
        ac.Xaxis(param, start, stop, steps, mode=mode, offset=offset)
        .run(param.owner._model)
        .get("/xaxis")
    )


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
    """Executes a dual axis sweep analysis on two parameters of a model."""
    return X2Axis(
        param1,
        start1,
        stop1,
        steps1,
        param2,
        start2,
        stop2,
        steps2,
        mode1,
        mode2,
        offset1,
        offset2,
        **kwargs,
    ).run()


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
    """Executes a triple axis sweep analysis on three parameters of a model."""
    return X3Axis(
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
        mode1,
        mode2,
        mode3,
        offset1,
        offset2,
        offset3,
        **kwargs,
    ).run()
