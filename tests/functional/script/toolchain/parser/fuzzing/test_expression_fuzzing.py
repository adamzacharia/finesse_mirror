"""Kat parser expression fuzzing tests."""

from hypothesis import given, settings, note
from ......util import recursive_expressions


@given(expression=recursive_expressions())
@settings(deadline=1000)  # See #292.
def test_expression_fuzzing(compare_parsed_value, expression):
    note(f"Expression: {repr(expression)}")
    compare_parsed_value(expression, exact=False)
