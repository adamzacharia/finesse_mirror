"""Kat file parser analysis (action tree) parsing fuzzing tests."""

from hypothesis import given, assume
from hypothesis.strategies import from_regex
from ..util import RESERVED_NAMES, dedent_multiline


@given(name=from_regex("^[a-zA-Z_][a-zA-Z0-9_]*$", fullmatch=True))
def test_component_name_fuzzing(compiler, name):
    """Test that valid component names parse properly."""
    assume(name not in RESERVED_NAMES)
    compiler.compile(f"mirror {name}")


@given(name=from_regex("^[a-zA-Z_][a-zA-Z0-9_]*$", fullmatch=True))
def test_analysis_name_fuzzing(compiler, name):
    """Test that valid analysis names parse properly."""
    assume(name != "m1" and name not in RESERVED_NAMES)
    compiler.compile(
        dedent_multiline(
            f"""
            mirror m1
            xaxis(m1.phi, lin, 0, 90, 100, name='{name}')
            """
        )
    )
