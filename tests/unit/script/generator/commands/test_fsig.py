"""Kat script fsig command generator unit tests."""


def test_fsig_canonical(generator, model):
    """Test dumped canonical kat script for fsig command."""
    # No fsig by default.
    assert generator.command_script(model, "model", "fsig") is None

    model.fsig.f = None
    assert generator.command_script(model, "model", "fsig") is None

    model.fsig.f = 10
    assert generator.command_script(model, "model", "fsig") == ["model fsig 10"]

    model.fsig.f = 20
    assert generator.command_script(model, "model", "fsig") == ["model fsig 20"]
