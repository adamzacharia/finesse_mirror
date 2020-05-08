"""Kat script lambda command generator unit tests."""


def test_lambda_canonical(generator, model):
    """Test dumped canonical kat script for lambda command."""
    model.lambda0 = 1064e-9
    assert generator.command_canonical_script(model, "lambda") == "lambda 1.064e-06"
    model.lambda0 = 1550e-9
    assert generator.command_canonical_script(model, "lambda") == "lambda 1.55e-06"
