"""Kat file parser expression parsing fuzzing tests."""

from hypothesis import given, note
from .....util import EXPRESSIONS


@given(value=EXPRESSIONS)
def test_expression_fuzzing(parser, nobuild_parser, value):
    """Test that integers parse properly."""
    note(f"Expression: {value}")

    try:
        value = eval(value)
    except (OverflowError, ZeroDivisionError):
        # Not much we can do.
        return

    nobuild_parser.assert_first_arg_equals(
        parser.parse(f"model fakefield {value}"), value, evaluate=True
    )
