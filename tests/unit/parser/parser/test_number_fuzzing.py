"""Kat file parser value parsing fuzzing tests."""

from hypothesis import given
from hypothesis.strategies import floats


@given(value=floats(allow_nan=False, allow_infinity=False))
def test_wavelength_value_fuzzing(parser, value):
    """Test that valid component names parse properly."""
    parser.parse(f"lambda {value}")
