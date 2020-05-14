"""Kat script custom function tests."""

import pytest


def test_custom_function_registration__existing_name_invalid(
    mock_katspec_instance, custom_function_1
):
    """Test that trying to register a custom function with an existing name throws an error."""
    with pytest.raises(ValueError):
        mock_katspec_instance.register_function("abs", custom_function_1)
