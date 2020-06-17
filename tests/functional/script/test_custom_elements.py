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
    assert (
        mock_katspec_instance.namespace_field_adapter("isolator").ptype
        == custom_element
    )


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
        "amplitude_detector", custom_detector, overwrite=True
    )
    assert (
        mock_katspec_instance.namespace_field_adapter("amplitude_detector").ptype
        == custom_detector
    )


def test_custom_component_registration_highest_priority(
    mock_katspec_instance, custom_element
):
    """Test that registering a custom component with highest priority works."""
    mock_katspec_instance.register_element(
        "myelement", custom_element, priority="highest"
    )
    # Should be one lower than the default lowest priority adapter, which is 0.
    assert mock_katspec_instance.namespace_priority("myelement") == -1


def test_custom_component_registration_lowest_priority(
    mock_katspec_instance, custom_element
):
    """Test that registering a custom component with lowest priority works."""
    # Existing lowest priority namespace.
    lowest_priority = max(
        mock_katspec_instance._variable_field_namespace_priority.values()
    )

    mock_katspec_instance.register_element(
        "myelement", custom_element, priority="lowest"
    )
    # Should be one higher than the default highest priority adapter.
    assert mock_katspec_instance.namespace_priority("myelement") == lowest_priority + 1


def test_custom_component_registration_mid_priority(
    mock_katspec_instance, custom_element
):
    """Test that registering a custom component with mid priority works."""
    # Register element with priority lower (higher value) than a modulator.
    mock_katspec_instance.register_element(
        "myelement",
        custom_element,
        priority=mock_katspec_instance.namespace_priority("modulator") + 1,
    )
    assert mock_katspec_instance.namespace_priority(
        "myelement"
    ) > mock_katspec_instance.namespace_priority("modulator")
