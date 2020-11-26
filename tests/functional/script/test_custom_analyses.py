"""Kat script custom analysis tests."""

import pytest


def test_custom_analysis_registration__existing_name__invalid_without_flag(
    mock_katspec_instance, custom_analysis
):
    """Test that registering a custom analysis with an existing name without the overwrite flag is \
    invalid."""
    with pytest.raises(KeyError):
        mock_katspec_instance.register_analysis("xaxis", custom_analysis)


def test_custom_analysis_registration__existing_name__valid_with_flag(
    mock_katspec_instance, custom_analysis
):
    """Test that registering a custom analysis with an existing name with the overwrite flag is \
    valid."""
    mock_katspec_instance.register_analysis("xaxis", custom_analysis, overwrite=True)
    assert mock_katspec_instance.directives["xaxis"].ptype == custom_analysis
