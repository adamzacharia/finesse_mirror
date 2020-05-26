"""Kat script custom function tests."""

import pytest


def test_custom_function_registration__existing_name__invalid_without_flag(
    mock_katspec_instance, custom_function_1
):
    """Test that registering a custom function with an existing name without the overwrite flag \
    is invalid."""
    with pytest.raises(ValueError):
        mock_katspec_instance.register_function("abs", custom_function_1)


def test_custom_function_registration__existing_name__valid_with_flag(
    mock_katspec_instance, custom_function_1
):
    """Test that registering a custom function with an existing name with the overwrite flag is \
    valid."""
    mock_katspec_instance.register_function("abs", custom_function_1, overwrite=True)
    # Inject 0 into the function. This only works because the custom function accepts 0 as input.
    assert mock_katspec_instance.functions["abs"](0).eval() == custom_function_1(0)
