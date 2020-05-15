"""Kat script custom element tests."""

import pytest


def test_custom_component_registration__existing_name_invalid(
    mock_katspec_instance, custom_element
):
    """Test that trying to register a custom component with an existing name throws an error."""
    with pytest.raises(ValueError):
        mock_katspec_instance.register_element("isolator", custom_element)


def test_custom_detector_registration__existing_name_invalid(
    mock_katspec_instance, custom_detector
):
    """Test that trying to register a custom detector with an existing name throws an error."""
    with pytest.raises(ValueError):
        mock_katspec_instance.register_element("amplitude_detector", custom_detector)
