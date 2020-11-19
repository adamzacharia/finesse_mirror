"""Test fsig command parsing."""


def test_fsig(parser):
    """Test that the fsig command parses correctly."""
    model = parser.parse("fsig 10")
    assert model.fsig.f.value == 10

    model = parser.parse("fsig 3.141")
    assert model.fsig.f.value == 3.141
