"""Kat file parser syntax error message suggestion tests."""

import pytest
from finesse.script import KatParserError


def test_almost_correct_component_syntax_error_suggests_fixes(syntax_parser):
    """Test that almost correct component syntax errors result in useful error messages."""
    with pytest.raises(KatParserError, match=r"laser"):
        syntax_parser.parse("las l1")
    with pytest.raises(KatParserError, match=r"lens"):
        syntax_parser.parse("len l1")
    with pytest.raises(KatParserError, match=r"isolator"):
        syntax_parser.parse("iso isol1")


def test_completely_wrong_component_syntax_error_gives_error(syntax_parser):
    """Test that completely wrong component syntax errors still give a useful error message."""
    with pytest.raises(KatParserError, match=r"xyz"):
        syntax_parser.parse("xyz l1")
    with pytest.raises(KatParserError, match=r"abcdefghij"):
        syntax_parser.parse("abcdefghij l1")
