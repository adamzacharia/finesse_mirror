"""Kat file parser namespace syntax tests."""

import pytest
from finesse.script import KatParserError


def test_default_namespace(parser):
    """Test that the default namespace is "model"."""
    model_with = parser.parse("model lambda 1550e-9")
    model_without = parser.parse("lambda 1550e-9")
    assert model_with.lambda0 == model_without.lambda0 == 1550e-9


def test_component_namespace(parser):
    """Test that a component namespace is correctly recognised."""
    model = parser.parse("laser l1 P=10")
    assert float(model.l1.P) == 10


def test_ambiguous_namespace(parser, mock_katspec_instance):
    """Test that providing an ambiguous field without a namespace causes an error."""
    # Register an action with the same name as another command.
    mock_katspec_instance.register_action("lambda", object)

    with pytest.raises(KatParserError):
        parser.parse("lambda 1064e-9")
