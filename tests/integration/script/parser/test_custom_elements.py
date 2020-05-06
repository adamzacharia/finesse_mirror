"""Kat file parser custom element tests."""

import pytest
from finesse.components import Isolator
from finesse.detectors import AmplitudeDetector
from finesse.element import model_parameter, Rebuild


@model_parameter("S", 0.0, Rebuild.PlaneWave)
class MyIsolator(Isolator):
    # Override default S value.
    def __init__(self, name, S=3.141):
        super().__init__(name, S)


@model_parameter("f", None, Rebuild.Frequencies, units="Hz")
class MyDetector(AmplitudeDetector):
    # Override default f value.
    def __init__(self, name, node, f=3.141, **kwargs):
        super().__init__(name, node, f, **kwargs)


def test_custom_component_registration(parser, mock_katspec_instance):
    """Test that registering a custom component works."""
    mock_katspec_instance.register_element("myisolator", MyIsolator)

    model = parser.parse("myisolator isol1")
    assert float(model.isol1.S) == 3.141


def test_custom_component_registration__existing_name_invalid(
    parser, mock_katspec_instance
):
    """Test that trying to register a custom component with an existing name throws an error."""
    with pytest.raises(ValueError):
        mock_katspec_instance.register_element("isolator", MyIsolator)


def test_custom_detector_registration(parser, mock_katspec_instance):
    """Test that registering a custom detector works."""
    mock_katspec_instance.register_element("mydetector", MyDetector)

    model = parser.parse(
        """
    mirror m1
    mydetector ad1 m1.p1.o
    """
    )
    assert float(model.ad1.f) == 3.141


def test_custom_detector_registration__existing_name_invalid(
    parser, mock_katspec_instance
):
    """Test that trying to register a custom detector with an existing name throws an error."""
    with pytest.raises(ValueError):
        mock_katspec_instance.register_element("amplitude_detector", MyDetector)
