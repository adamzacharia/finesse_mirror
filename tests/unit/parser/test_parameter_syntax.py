# pylint: disable=no-member

"""Kat file parser parameter syntax tests."""

import pytest
from finesse.parse import KatParserError


def test_multi_line_on_single_line(parser):
    """Test mutli-line parameters work on single lines too."""
    parser.parse("l l1 (1 0)")
    parser.parse("l l1 ( 1 0 )")
    parser.parse("l l1 (1 0 k1=1 k2=2)")


def test_positional_parameters_only(parser):
    """Test positional parameters only, i.e. Finesse 2 style."""
    # Single-line.
    parser.parse("l l1 1 0")
    parser.parse("l l1 1 0 1 n1")
    # Multi-line.
    parser.parse("l l1 (1 0)")
    parser.parse("l l1 (1 0 1 n1)")


def test_keyword_parameters_only(parser):
    """Test keyword parameters only."""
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


def test_positional_and_keyword_parameters(parser):
    """Test both positional and keyword parameters."""
    # Single-line.
    parser.parse("l l1 1 k1=1")
    parser.parse("l l1 1 0 k1=1 k2=2")
    # Multi-line.
    parser.parse("l l1 (1 k1=1)")
    parser.parse("l l1 (1 0 k1=1 k2=2)")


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
