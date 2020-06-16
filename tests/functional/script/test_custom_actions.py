"""Kat script custom action tests."""

import pytest


def test_custom_action_registration__existing_name__invalid_without_flag(
    mock_katspec_instance, custom_action
):
    """Test that registering a custom action with an existing name without the overwrite flag is \
    invalid."""
    with pytest.raises(ValueError):
        mock_katspec_instance.register_action("xaxis", custom_action)


def test_custom_action_registration__existing_name__valid_with_flag(
    mock_katspec_instance, custom_action
):
    """Test that registering a custom action with an existing name with the overwrite flag is \
    valid."""
    mock_katspec_instance.register_action("xaxis", custom_action, overwrite=True)
    assert (
        mock_katspec_instance.namespace_field_adapter("analysis", "xaxis").ptype
        == custom_action
    )
