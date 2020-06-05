"""Kat file parser custom element tests."""


def test_custom_component_registration(parser, mock_katspec_instance, custom_element):
    """Test that registering a custom component works."""
    mock_katspec_instance.register_element("custom_element", custom_element)

    model = parser.parse("custom_element isol1")
    assert float(model.isol1.S) == 3.141


def test_custom_detector_registration(parser, mock_katspec_instance, custom_detector):
    """Test that registering a custom detector works."""
    mock_katspec_instance.register_element("custom_detector", custom_detector)

    model = parser.parse(
        """
        mirror m1
        custom_detector ad1 m1.p1.o
        """
    )
    assert float(model.ad1.f) == 3.141
