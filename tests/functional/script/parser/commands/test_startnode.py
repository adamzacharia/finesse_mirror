"""Test startnode command parsing."""

from .....util import assert_nodes_equivalent


def test_startnode(parser):
    """Test that the startnode command parses correctly."""
    model = parser.parse(
        """
        bs bs1
        model startnode bs1.p1.o
        """
    )
    assert_nodes_equivalent(model.startnode, model.bs1.p1.o)


def test_startnode_implied_namespace(parser):
    """Test that the startnode command without "model" parses correctly."""
    model_with = parser.parse(
        """
        bs bs1
        model startnode bs1.p1.o
        """
    )

    model_without = parser.parse(
        """
        bs bs1
        startnode bs1.p1.o
        """
    )

    assert_nodes_equivalent(model_with.startnode, model_without.startnode)
