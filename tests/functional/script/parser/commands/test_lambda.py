"""Test lambda command parsing."""


def test_lambda(parser):
    """Test that the lambda command parses correctly."""
    model = parser.parse("lambda 1550e-9")
    assert model.lambda0 == 1550e-9
