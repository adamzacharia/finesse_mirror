"""Kat script modes command generator unit tests."""


def test_modes_canonical(generator, model):
    """Test dumped canonical kat script for modes command."""
    model.select_modes("off")
    assert generator.command_script(model, "model", "modes") == "model modes [[0, 0]]"

    model.select_modes([[0, 1], [1, 0], [3, 4]])
    assert (
        generator.command_script(model, "model", "modes")
        == "model modes [[0, 1], [1, 0], [3, 4]]"
    )
