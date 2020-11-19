"""Script test fixtures."""

import pytest
from finesse.components import Isolator
from finesse.detectors import AmplitudeDetector
from finesse.parameter import model_parameter, Rebuild
from finesse.analysis.actions import Xaxis


@model_parameter("S", "Power suppression", 0.0, Rebuild.PlaneWave)
class CustomIsolator(Isolator):
    """Custom element."""

    # Override default S value.
    def __init__(self, name, S=3.141):
        super().__init__(name, S)


@model_parameter("f", "Frequency", None, Rebuild.Frequencies, units="Hz")
class CustomDetector(AmplitudeDetector):
    """Custom detector."""

    # Override default f value.
    def __init__(self, name, node, f=3.141, **kwargs):
        super().__init__(name, node, f, **kwargs)


class CustomAnalysis(Xaxis):
    """Custom analysis."""

    # Override default name.
    # We can't use *args and **kwargs here because of the way the generator inspects the signature.
    def __init__(
        self,
        parameter,
        mode,
        start,
        stop,
        steps,
        *,
        offset=False,
        pre_step=None,
        post_step=None,
        on_complete=None
    ):
        super().__init__(
            parameter,
            mode,
            start,
            stop,
            steps,
            offset=False,
            pre_step=None,
            post_step=None,
            on_complete=None,
            name="custom_analysis",
        )


@pytest.fixture(scope="package")
def custom_element():
    return CustomIsolator


@pytest.fixture(scope="package")
def custom_detector():
    return CustomDetector


@pytest.fixture(scope="package")
def custom_analysis():
    return CustomAnalysis


@pytest.fixture(scope="package")
def custom_function_1():
    """Custom function with one argument."""
    return lambda x: x ** 3


@pytest.fixture(scope="package")
def custom_function_2():
    """Custom function with two arguments."""
    return lambda x, y: x * y
