"""Kat file parser namespace syntax tests."""


def test_default_namespace(parser):
    """Test that the default namespace is "model"."""
    model_with = parser.parse("model lambda 1550e-9")
    model_without = parser.parse("lambda 1550e-9")
    assert model_with.lambda0 == model_without.lambda0 == 1550e-9


def test_component_namespace(parser):
    """Test that a component namespace is correctly recognised."""
    model = parser.parse("laser l1 P=10")
    assert float(model.l1.P) == 10
