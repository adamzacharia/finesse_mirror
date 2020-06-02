"""Kat script modes command generator unit tests."""

from finesse.script.spec import TemplateSpec


def test_modes_canonical(generator, model):
    """Test dumped canonical kat script for modes command."""
    model.select_modes("off")
    assert generator.command_script(model, "model", "modes") is None

    model.select_modes([[0, 1], [1, 0], [3, 4]])
    assert (
        generator.command_script(model, "model", "modes")
        == "model modes [[0, 1], [1, 0], [3, 4]]"
    )


def test_modes_canonical__keyword_arg_mode(generator, model):
    """Test dumped canonical kat script for modes command, in keyword argument mode."""
    model.select_modes("off")
    assert (
        generator.command_script(
            model, "model", "modes", template_flags=TemplateSpec.KWARGS
        )
        is None
    )

    model.select_modes([[0, 1], [1, 0], [3, 4]])
    assert (
        generator.command_script(
            model, "model", "modes", template_flags=TemplateSpec.KWARGS
        )
        == "model modes modes=[[0, 1], [1, 0], [3, 4]]"
    )
