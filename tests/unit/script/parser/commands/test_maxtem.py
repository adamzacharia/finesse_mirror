"""Test maxtem command parsing."""


def test_maxtem(parser):
    """Test that the maxtem command parses correctly."""
    model = parser.parse("model maxtem 5")
    assert model.maxtem == 5


def test_maxtem_implied_namespace(parser):
    """Test that the maxtem command without "model" parses correctly."""
    model_with = parser.parse("model maxtem 10")
    model_without = parser.parse("maxtem 10")

    assert model_with.maxtem == model_without.maxtem
