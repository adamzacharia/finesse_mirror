"""Kat file parser expression parsing fuzzing tests."""

from hypothesis import given, note
from .....util import recursive_expressions


@given(value=recursive_expressions())
def test_expression_fuzzing(syntax_parser, value):
    """Test that expressions parse properly."""
    note(f"Expression: {value}")

    try:
        value = eval(value)
    except (OverflowError, ZeroDivisionError):
        # Not much we can do.
        return

    result = syntax_parser.parse(f"model fakefield {value}")
    rval = result["fakefield"].args[0]

    try:
        rval = rval.eval()
    except AttributeError:
        pass

    assert rval == value
