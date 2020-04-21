"""Kat file parser analysis (action tree) parsing fuzzing tests."""

from hypothesis import given, assume
from hypothesis.strategies import from_regex


@given(name=from_regex("^[a-zA-Z_][a-zA-Z0-9_]*$"))
def test_component_name_fuzzing(parser, name):
    """Test that valid component names parse properly."""
    parser.parse(f"mirror {name}")


@given(name=from_regex("^[a-zA-Z_][a-zA-Z0-9_]*$"))
def test_analysis_name_fuzzing(parser, name):
    """Test that valid analysis names parse properly."""
    assume(name != "m1")
    parser.parse(
        f"""
    mirror m1
    xaxis ( m1.phi lin 0 90 100 name={name} )
    """
    )
