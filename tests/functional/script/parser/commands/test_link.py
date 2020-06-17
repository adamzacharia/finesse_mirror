"""Test link command parsing."""

from .....util import assert_models_equivalent


def test_link(parser):
    """Test that the link command parses correctly."""
    model = parser.parse(
        """
        laser l1
        mirror m1
        mirror m2
        link l1 m1 m2
        """
    )

    assert model.path(model.l1.p1.o, model.m2.p1.i)


def test_link_implied_namespace(parser):
    """Test that the lambda command without "model" parses correctly."""
    model_with = parser.parse(
        """
        laser l1
        mirror m1
        mirror m2
        model link l1 m1 m2
        """
    )
    model_without = parser.parse(
        """
        laser l1
        mirror m1
        mirror m2
        link l1 m1 m2
        """
    )

    assert_models_equivalent(model_with, model_without)
