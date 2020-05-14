"""Kat file generator custom element tests."""

from finesse.script.generator import KatGenerator


def test_custom_element_registration(model, mock_katspec_instance, custom_element):
    """Test that registering a custom element works."""
    mock_katspec_instance.register_element("custom_element", custom_element)
    # NOTE: don't use a fixture for generator; instantiate it again here so it uses the mock KatSpec
    # instance.
    generator = KatGenerator()

    model.add(custom_element("isol1"))

    assert "custom_element isol1" in generator.dump(model)
    assert "custom_element isol1 S=3.141" in generator.dump(model, full=True)
