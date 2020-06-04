"""Kat file parser number parsing fuzzing tests."""

import numpy as np
from hypothesis import given, assume
from hypothesis.strategies import integers, floats, complex_numbers


_INT_DTYPE_INFO = np.iinfo(np.int32)
MIN_INT = _INT_DTYPE_INFO.min
MAX_INT = _INT_DTYPE_INFO.max


# Need bounds on integers. See #119.
@given(value=integers(min_value=MIN_INT, max_value=MAX_INT))
def test_integer_fuzzing(parser, nobuild_parser, value):
    """Test that integers parse properly."""
    nobuild_parser.assert_first_arg_equals(
        parser.parse(f"model fakefield {value}"), value
    )


@given(value=floats(allow_nan=False, allow_infinity=True))
def test_float_fuzzing(parser, nobuild_parser, value):
    """Test that floats parse properly."""
    assume(not str(value).endswith("e"))

    nobuild_parser.assert_first_arg_equals(
        parser.parse(f"model fakefield {value}"), value
    )


@given(value=complex_numbers(allow_nan=False, allow_infinity=False))
def test_complex_fuzzing(parser, nobuild_parser, value):
    """Test that complex numbers parse properly."""
    nobuild_parser.assert_first_arg_equals(
        parser.parse(f"model fakefield {value}"), value, evaluate=True
    )
