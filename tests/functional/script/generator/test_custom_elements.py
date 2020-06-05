"""Kat file generator custom element tests."""

from finesse.script.generator import KatGenerator


def test_custom_element_registration__one_name(
    model, mock_katspec_instance, custom_element
):
    """Test that registering a custom element with one name works."""
    mock_katspec_instance.register_element("custom_element", custom_element)
    # NOTE: don't use a fixture for generator; instantiate it again here so it uses the mock KatSpec
    # instance.
    generator = KatGenerator()

    model.add(custom_element("isol1"))

    assert "custom_element isol1" in generator.dump(model)
    assert "custom_element isol1 S=3.141" in generator.dump(model, full=True)


def test_custom_element_registration__two_names(
    model, mock_katspec_instance, custom_element
):
    """Test that registering a custom element with two names works.

    When two names are specified, the first is the full name and the second is the short name.
    These are used depending on the dump mode.
    """
    mock_katspec_instance.register_element(("custom_element", "celem"), custom_element)
    # NOTE: don't use a fixture for generator; instantiate it again here so it uses the mock KatSpec
    # instance.
    generator = KatGenerator()

    model.add(custom_element("isol1"))

    assert "celem isol1" in generator.dump(model)
    assert "custom_element isol1 S=3.141" in generator.dump(model, full=True)
