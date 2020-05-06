"""Kat file parser custom function tests."""

import operator
import pytest
from finesse.element import Operation, CONSTANTS

my_function = lambda x: Operation(operator.abs, x)
my_function_customop = lambda x: Operation(lambda x: x ** 3, x)


def test_custom_function_registration__builtin_operator(parser, mock_katspec_instance):
    """Test that registering a custom function with a built-in operator works."""
    mock_katspec_instance.register_function("customfunc", my_function)

    model = parser.parse("laser l1 P=customfunc(pi)")
    assert model.l1.P.eval() == float(CONSTANTS["pi"])


def test_custom_function_registration__custom_operator(parser, mock_katspec_instance):
    """Test that registering a custom function with a custom operator works."""
    mock_katspec_instance.register_function("customfunc", my_function_customop)

    model = parser.parse("laser l1 P=customfunc(pi)")
    assert model.l1.P.eval() == float(CONSTANTS["pi"]) ** 3


def test_custom_function_registration__existing_name_invalid(
    parser, mock_katspec_instance
):
    """Test that trying to register a custom function with an existing name throws an error."""
    with pytest.raises(ValueError):
        mock_katspec_instance.register_function("abs", my_function)
