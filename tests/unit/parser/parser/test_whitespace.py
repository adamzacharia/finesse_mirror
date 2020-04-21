"""Kat file parser whitespace tests."""


def test_whitespace_doesnt_matter__single_line(parser):
    """Test single-line whitespace doesn't matter."""
    parser.parse("   l      l1    (    1   0  )  ")


def test_whitespace_doesnt_matter__multi_line(parser):
    """Test multi-line whitespace inside parentheses doesn't matter."""
    parser.parse(
        """
        l l1 (
        1
        0
    )   """
    )
