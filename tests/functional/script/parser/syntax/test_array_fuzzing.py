"""Kat file parser expression parsing fuzzing tests."""

from hypothesis import given, note
from .....util import recursive_arrays


@given(value=recursive_arrays(operations=True))
def test_array_fuzzing(syntax_parser, value):
    """Test that arrays parse properly."""
    array = f"[{', '.join([str(item) for item in value])}]"

    note(f"Array: {array}")

    result = syntax_parser.parse(f"model fakefield {array}")
    rval = result["fakefield"].args[0]

    try:
        rval = rval.eval()
    except AttributeError:
        pass

    assert rval == value
