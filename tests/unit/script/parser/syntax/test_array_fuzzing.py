"""Kat file parser expression parsing fuzzing tests."""

from hypothesis import given, note
from .....util import recursive_arrays


@given(value=recursive_arrays(operations=True))
def test_array_fuzzing(parser, nobuild_parser, value):
    """Test that arrays parse properly."""
    strvalue = f"[{', '.join([str(item) for item in value])}]"

    note(f"Array: {strvalue}")

    nobuild_parser.assert_first_arg_equals(
        parser.parse(f"model fakefield {strvalue}"), value, evaluate=True
    )
