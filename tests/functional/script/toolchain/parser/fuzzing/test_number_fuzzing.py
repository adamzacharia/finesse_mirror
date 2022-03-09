"""Kat parser number fuzzing tests."""

import numpy as np
from hypothesis import given, assume, settings
from hypothesis.strategies import integers, floats, complex_numbers


_INT_DTYPE_INFO = np.iinfo(np.int32)
MIN_INT = _INT_DTYPE_INFO.min
MAX_INT = _INT_DTYPE_INFO.max


# Need bounds on integers due to Numpy. See #119.
@given(number=integers(min_value=MIN_INT, max_value=MAX_INT))
@settings(deadline=1000)  # See #292.
def test_integer_fuzzing(compare_parsed_value, number):
    compare_parsed_value(number)


@given(number=floats(allow_nan=False, allow_infinity=True))
@settings(deadline=1000)  # See #292.
def test_float_fuzzing(compare_parsed_value, number):
    assume(not str(number).endswith("e"))
    compare_parsed_value(number)


@given(number=complex_numbers(allow_nan=False, allow_infinity=False))
@settings(deadline=1000)  # See #292.
def test_complex_fuzzing(compare_parsed_value, number):
    compare_parsed_value(number)
