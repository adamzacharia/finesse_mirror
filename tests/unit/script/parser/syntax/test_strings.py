"""Kat file parser string syntax tests."""

import pytest
from finesse.script import KatParserError


def test_strings(parser, mock_parser_fakebuild):
    """Test that strings are correctly parsed."""
    assert mock_parser_fakebuild.get_args(
        parser.parse('model fakefield "my string"')
    ) == (["my string"], {})
    assert mock_parser_fakebuild.get_args(
        parser.parse("model fakefield 'my string'")
    ) == (["my string"], {})

    assert mock_parser_fakebuild.get_args(
        parser.parse("model fakefield \"my string\" 'my string'")
    ) == (["my string"] * 2, {})
    assert mock_parser_fakebuild.get_args(
        parser.parse("model fakefield 'my string' \"my string\"")
    ) == (["my string"] * 2, {})

    assert mock_parser_fakebuild.get_args(
        parser.parse("model fakefield \"'my string'\"")
    ) == (["'my string'"], {})
    assert mock_parser_fakebuild.get_args(
        parser.parse("model fakefield '\"my string\"'")
    ) == (['"my string"'], {})


def test_strings_cannot_have_newlines(parser, mock_parser_fakebuild):
    """Test that strings cannot contain newline characters."""
    with pytest.raises(KatParserError):
        parser.parse('model fakefield "my \nstring"')
    with pytest.raises(KatParserError):
        parser.parse('model fakefield "my \rstring"')
    with pytest.raises(KatParserError):
        parser.parse('model fakefield "my \n\rstring"')
    with pytest.raises(KatParserError):
        parser.parse('model fakefield "my \r\nstring"')
    with pytest.raises(KatParserError):
        parser.parse('model fakefield "\n\nmy\r\n\r \n \r \r\nstr\n\ring\n\r"')
