"""Kat parser array fuzzing tests."""

from hypothesis import given, settings, note
from ......util import recursive_arrays


@given(array=recursive_arrays(operations=True))
@settings(deadline=1000)  # See #292.
def test_array_fuzzing(compare_parsed_value, array):
    """Test that arrays parse properly."""
    note(f"Array: {repr(array)}")
    compare_parsed_value(array)
