"""Kat file parser number parsing fuzzing tests."""

from hypothesis import given, assume
from hypothesis.strategies import floats


@given(value=floats(allow_nan=False, allow_infinity=False))
def test_wavelength_value_fuzzing(parser, value):
    """Test that valid component names parse properly."""
    assume(not str(value).endswith("e"))
    model = parser.parse(f"lambda {value}")
    assert model.lambda0 == value
