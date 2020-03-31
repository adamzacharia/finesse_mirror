"""Kat file parser tests."""

import pytest
from finesse.parse import KatParserError
from .fixtures.parser import parser


def test_multi_line_on_single_line(parser):
    """Test mutli-line parameters work on single lines too."""
    parser.parse("l l1 (1 0)")
    parser.parse("l l1 ( 1 0 )")
    parser.parse("l l1 (1 0 k1=1 k2=2)")


def test_whitespace_doesnt_matter(parser):
    """Test whitespace doesn't matter."""
    # Single-line.
    parser.parse("   l      l1    1     0   ")
    # Multi-line.
    parser.parse("   l      l1    (    1   0  )  ")
    parser.parse(
        """
        l l1 (
        1
        0
    )   """
    )


def test_positional_args_only(parser):
    """Test positional arguments only, i.e. Finesse 2 style."""
    # Single-line.
    parser.parse("l l1 1 0")
    parser.parse("l l1 1 0 1 n1")
    # Multi-line.
    parser.parse("l l1 (1 0)")
    parser.parse("l l1 (1 0 1 n1)")


def test_keyword_args_only(parser):
    """Test keyword arguments only."""
    # Single-line.
    parser.parse("l l1 k1=1")
    parser.parse("l l1 k1=1 k2=2")
    parser.parse("l l1 k1 = 1 k2=2")
    parser.parse("l l1 k1 = 1 k2 = 2")
    # Multi-line.
    parser.parse("l l1 (k1=1)")
    parser.parse("l l1 (k1=1 k2=2)")
    parser.parse("l l1 (k1 = 1 k2=2)")
    parser.parse("l l1 (k1 = 1 k2 = 2)")


def test_positional_and_keyword_args(parser):
    """Test both positional and keyword arguments."""
    # Single-line.
    parser.parse("l l1 1 k1=1")
    parser.parse("l l1 1 0 k1=1 k2=2")
    # Multi-line.
    parser.parse("l l1 (1 k1=1)")
    parser.parse("l l1 (1 0 k1=1 k2=2)")


def test_no_name_invalid(parser):
    """Test with no name."""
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


def test_positional_after_keyword_args_invalid(parser):
    """Test that specifying a positional argument after a keyword argument is invalid."""
    # Single-line.
    with pytest.raises(KatParserError):
        parser.parse("l l1 1 0 k1=1 k2=2 0")
    with pytest.raises(KatParserError):
        parser.parse("l l1 1 0 k1=1 k2=2 0 1 k3=3")
    with pytest.raises(KatParserError):
        parser.parse("l l1 1 0 k1=1 k2=2 str")
    # Multi-line.
    with pytest.raises(KatParserError):
        parser.parse("l l1 (1 0 k1=1 k2=2 0)")
    with pytest.raises(KatParserError):
        parser.parse("l l1 (1 0 k1=1 k2=2 0 1 k3=3)")
    with pytest.raises(KatParserError):
        parser.parse("l l1 (1 0 k1=1 k2=2 str)")
