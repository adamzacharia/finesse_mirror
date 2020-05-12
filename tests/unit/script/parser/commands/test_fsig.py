"""Test fsig command parsing."""


def test_fsig(parser):
    """Test that the fsig command parses correctly."""
    model = parser.parse("model fsig 10")
    assert model.fsig.f.value == 10

    model = parser.parse("model fsig 3.141")
    assert model.fsig.f.value == 3.141


def test_fsig_implied_namespace(parser):
    """Test that the fsig command without "model" parses correctly."""
    model_with = parser.parse("model fsig 10")
    model_without = parser.parse("fsig 10")

    assert model_with.fsig.f.value == model_without.fsig.f.value
