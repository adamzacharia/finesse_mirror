"""Kat script custom action tests."""

import pytest


def test_custom_action_registration__existing_name_invalid(
    mock_katspec_instance, custom_action
):
    """Test that trying to register a custom action with an existing name throws an error."""
    with pytest.raises(ValueError):
        mock_katspec_instance.register_action("xaxis", custom_action)
