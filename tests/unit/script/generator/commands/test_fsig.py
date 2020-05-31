"""Kat script fsig command generator unit tests."""

from finesse.script.spec import TemplateType


def test_fsig_canonical(generator, model):
    """Test dumped canonical kat script for fsig command."""
    # No fsig by default.
    assert generator.command_script(model, "model", "fsig") is None

    model.fsig.f = None
    assert generator.command_script(model, "model", "fsig") is None

    model.fsig.f = 10
    assert generator.command_script(model, "model", "fsig") == "model fsig 10"

    model.fsig.f = 20
    assert generator.command_script(model, "model", "fsig") == "model fsig 20"


def test_fsig_canonical__keyword_arg_mode(generator, model):
    """Test dumped canonical kat script for fsig command, in keyword argument mode."""
    # No fsig by default.
    assert (
        generator.command_script(
            model, "model", "fsig", template_type=TemplateType.KWARGS
        )
        is None
    )

    model.fsig.f = None
    assert (
        generator.command_script(
            model, "model", "fsig", template_type=TemplateType.KWARGS
        )
        is None
    )

    model.fsig.f = 10
    assert (
        generator.command_script(
            model, "model", "fsig", template_type=TemplateType.KWARGS
        )
        == "model fsig value=10"
    )

    model.fsig.f = 20
    assert (
        generator.command_script(
            model, "model", "fsig", template_type=TemplateType.KWARGS
        )
        == "model fsig value=20"
    )
