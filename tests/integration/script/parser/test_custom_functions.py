"""Kat file parser custom function tests."""

from finesse.element import CONSTANTS


def test_custom_function_registration__one_arg(
    parser, mock_katspec_instance, custom_function_1
):
    """Test that registering a custom function with one argument works."""
    mock_katspec_instance.register_function("custom_function", custom_function_1)

    model = parser.parse("laser l1 P=custom_function(pi)")
    assert model.l1.P.eval() == float(CONSTANTS["pi"]) ** 3


def test_custom_function_registration__two_args(
    parser, mock_katspec_instance, custom_function_2
):
    """Test that registering a custom function with two arguments works."""
    mock_katspec_instance.register_function("custom_function", custom_function_2)

    model = parser.parse("laser l1 P=custom_function(pi, pi)")
    assert model.l1.P.eval() == float(CONSTANTS["pi"] * CONSTANTS["pi"])
