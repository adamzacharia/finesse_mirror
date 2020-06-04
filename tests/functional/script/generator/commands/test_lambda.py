"""Kat script lambda command generator unit tests."""

from finesse.script.spec import TemplateSpec


def test_lambda_canonical(generator, model):
    """Test dumped canonical kat script for lambda command."""
    model.lambda0 = 1064e-9
    assert (
        generator.command_script(model, "model", "lambda") == "model lambda 1.064e-06"
    )
    model.lambda0 = 1550e-9
    assert generator.command_script(model, "model", "lambda") == "model lambda 1.55e-06"


def test_lambda_canonical__keyword_arg_mode(generator, model):
    """Test dumped canonical kat script for lambda command, in keyword argument mode."""
    model.lambda0 = 1064e-9
    assert (
        generator.command_script(
            model, "model", "lambda", template_flags=TemplateSpec.KWARGS
        )
        == "model lambda value=1.064e-06"
    )
    model.lambda0 = 1550e-9
    assert (
        generator.command_script(
            model, "model", "lambda", template_flags=TemplateSpec.KWARGS
        )
        == "model lambda value=1.55e-06"
    )
