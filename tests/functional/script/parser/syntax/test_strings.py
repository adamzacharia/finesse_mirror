"""Kat file parser string syntax tests."""

import pytest
from finesse.script import KatParserError
from ...data import STRINGS


def _test_string(syntax_parser, text_to_parse, expected):
    result = syntax_parser.parse(f"model fakefield {text_to_parse}")
    assert result["fakefield"].args[0] == expected


@pytest.mark.parametrize("string,expected", STRINGS)
def test_strings(syntax_parser, string, expected):
    """Test that strings are correctly parsed."""
    _test_string(syntax_parser, string, expected)


def test_strings_cannot_have_newlines(syntax_parser):
    """Test that strings cannot contain newline characters."""
    with pytest.raises(KatParserError, match=r"\""):
        syntax_parser.parse('model fakefield "my \nstring"')
    with pytest.raises(KatParserError, match=r"\""):
        syntax_parser.parse('model fakefield "my \n\rstring"')
    with pytest.raises(KatParserError, match=r"\""):
        syntax_parser.parse('model fakefield "my \r\nstring"')
    with pytest.raises(KatParserError, match=r"\""):
        syntax_parser.parse('model fakefield "\n\nmy\r\n\r \n \r \r\nstr\n\ring\n\r"')
