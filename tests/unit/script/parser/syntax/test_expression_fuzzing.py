"""Kat file parser expression parsing fuzzing tests."""

from hypothesis import given, note
from .....util import expressions


@given(value=expressions())
def test_expression_fuzzing(parser, nobuild_parser, value):
    """Test that integers parse properly."""
    note(f"Expression: {value}")
    nobuild_parser.assert_first_arg_equals(
        parser.parse(f"model fakefield {value}"), eval(value), evaluate=True
    )
