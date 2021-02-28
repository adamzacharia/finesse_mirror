"""Kat file parser expression parsing fuzzing tests."""

from hypothesis import given, note
from .....util import recursive_arrays


def stringify(array):
    if isinstance(array, list):
        return f"[{', '.join(stringify(item) for item in array)}]"
    return str(array)


@given(value=recursive_arrays(operations=True))
def test_array_fuzzing(syntax_parser, value):
    """Test that arrays parse properly."""
    array = stringify(value)
    note(f"Array: {array}")

    result = syntax_parser.parse(f"fakefield {array}")
    rval = result["fakefield"].args[0]

    try:
        rval = rval.eval()
    except AttributeError:
        pass

    assert rval == value
