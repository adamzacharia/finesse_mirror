# pylint: disable=no-member

"""Kat file parser component syntax tests."""

import pytest
from finesse.parse import KatParserError


def test_no_name_invalid(parser):
    """Test components with no name throw an error."""
    # Single-line.
    with pytest.raises(KatParserError):
        parser.parse("l 1")
    with pytest.raises(KatParserError):
        parser.parse("l 1 l1")
    with pytest.raises(KatParserError):
        parser.parse("l 1 k1=1")
    # Multi-line.
    with pytest.raises(KatParserError):
        parser.parse("l (1)")
    with pytest.raises(KatParserError):
        parser.parse("l (1 l1)")
    with pytest.raises(KatParserError):
        parser.parse("l (1 k1=1)")
