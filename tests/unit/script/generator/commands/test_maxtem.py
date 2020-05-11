"""Kat script maxtem command generator unit tests."""


def test_maxtem_canonical(generator, model):
    """Test dumped canonical kat script for maxtem command."""
    model.maxtem = 5
    assert generator.command_script(model, "model", "maxtem") == ["model maxtem 5"]
    model.maxtem = 0
    assert generator.command_script(model, "model", "maxtem") == ["model maxtem 0"]
    model.maxtem = "off"
    assert generator.command_script(model, "model", "maxtem") == ["model maxtem off"]
