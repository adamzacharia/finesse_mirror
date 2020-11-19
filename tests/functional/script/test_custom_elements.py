"""Kat script custom element tests."""

import pytest


def test_custom_component_registration__existing_name__invalid_without_flag(
    mock_katspec_instance, custom_element
):
    """Test that registering a custom component with an existing name without the overwrite flag \
    is invalid."""
    with pytest.raises(KeyError):
        mock_katspec_instance.register_element("isolator", custom_element)


def test_custom_component_registration__existing_name__valid_with_flag(
    mock_katspec_instance, custom_element
):
    """Test that registering a custom component with an existing name with the overwrite flag is \
    valid."""
    mock_katspec_instance.register_element("isolator", custom_element, overwrite=True)
    assert mock_katspec_instance.directives["isolator"].ptype == custom_element


def test_custom_detector_registration__existing_name__invalid_without_flag(
    mock_katspec_instance, custom_detector
):
    """Test that registering a custom detector with an existing name without the overwrite flag \
    is invalid."""
    with pytest.raises(KeyError):
        mock_katspec_instance.register_element("amplitude_detector", custom_detector)


def test_custom_detector_registration__existing_name__valid_with_flag(
    mock_katspec_instance, custom_detector
):
    """Test that registering a custom detector with an existing name with the overwrite flag is \
    valid."""
    mock_katspec_instance.register_element(
        "amplitude_detector", custom_detector, {}, overwrite=True
    )
    assert (
        mock_katspec_instance.directives["amplitude_detector"].ptype == custom_detector
    )
