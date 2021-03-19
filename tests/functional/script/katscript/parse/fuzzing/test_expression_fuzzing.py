"""Kat file parser expression parsing fuzzing tests."""

from hypothesis import given, note, assume
from ......util import recursive_expressions


# Some expressions produce errors that are hard to detect before evaluating, so we
# instead define some allowed failures.
ALLOWED_ERRORS = ["can't take floor of complex number.", "complex exponentiation"]


@given(value=recursive_expressions())
def test_expression_fuzzing(fuzz_value_parse, value):
    """Test that expressions parse properly."""
    note(f"Expression: {value}")

    try:
        fuzz_value_parse(value, value, exact=False)
    except ZeroDivisionError:
        # Nothing we can do.
        assume(False)
    except Exception as e:
        if str(e) in ALLOWED_ERRORS:
            assume(False)
        else:
            raise
