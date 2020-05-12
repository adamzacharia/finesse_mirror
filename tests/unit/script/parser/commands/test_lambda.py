"""Test lambda command parsing."""


def test_lambda(parser):
    """Test that the lambda command parses correctly."""
    model = parser.parse("model lambda 1550e-9")
    assert model.lambda0 == 1550e-9


def test_lambda_implied_namespace(parser):
    """Test that the lambda command without "model" parses correctly."""
    model_with = parser.parse("model lambda 1064e-9")
    model_without = parser.parse("lambda 1064e-9")

    assert model_with.lambda0 == model_without.lambda0
