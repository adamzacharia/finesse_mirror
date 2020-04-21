"""Kat file parser reference syntax tests."""


def test_reference(parser):
    """Test parameter reference syntax."""
    parser.parse("l l1 (P=&l2.P)")
