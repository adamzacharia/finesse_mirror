"""Kat file parser analysis (action tree) parsing fuzzing tests."""

from hypothesis import given, assume
from hypothesis.strategies import from_regex
from finesse import Model
from finesse.script.spec import KatSpec


# Names that are known to be invalid.
RESERVED_NAMES = dir(Model) + KatSpec().reserved_strings


@given(name=from_regex("^[a-zA-Z_][a-zA-Z0-9_]*$", fullmatch=True))
def test_component_name_fuzzing(parser, name):
    """Test that valid component names parse properly."""
    assume(name not in RESERVED_NAMES)
    parser.parse(f"mirror {name}")


@given(name=from_regex("^[a-zA-Z_][a-zA-Z0-9_]*$", fullmatch=True))
def test_analysis_name_fuzzing(parser, name):
    """Test that valid analysis names parse properly."""
    assume(name != "m1" and name not in RESERVED_NAMES)
    parser.parse(
        f"""
    mirror m1
    analysis xaxis (
        m1.phi lin 0 90 100 name='{name}'
    )
    """
    )
