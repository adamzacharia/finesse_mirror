"""Kat script link command generator unit tests."""


def test_link(generator, model):
    """Test that the link command does not dump to kat script."""
    assert generator.command_script(model, "model", "link") is None
