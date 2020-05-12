"""Kat file parser syntax error message suggestion tests."""

import pytest
from finesse.script import KatParserError


def test_almost_correct_component_syntax_error_suggests_fixes(
    parser, mock_parser_fakebuild
):
    """Test that almost correct component syntax errors result in useful error messages."""
    with pytest.raises(KatParserError, match=r"laser"):
        parser.parse("las l1")
    with pytest.raises(KatParserError, match=r"lens"):
        parser.parse("len l1")
    with pytest.raises(KatParserError, match=r"isolator"):
        parser.parse("iso isol1")


def test_completely_wrong_component_syntax_error_gives_error(
    parser, mock_parser_fakebuild
):
    """Test that completely wrong component syntax errors still give a useful error message."""
    with pytest.raises(KatParserError, match=r"xyz"):
        parser.parse("xyz l1")
    with pytest.raises(KatParserError, match=r"abcdefghij"):
        parser.parse("abcdefghij l1")
