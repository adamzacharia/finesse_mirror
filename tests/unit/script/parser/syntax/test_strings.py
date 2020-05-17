"""Kat file parser string syntax tests."""

import pytest
from finesse.script import KatParserError


def test_strings(parser, nobuild_parser):
    """Test that strings are correctly parsed."""
    assert nobuild_parser.get_args(parser.parse('model fakefield "my string"')) == (
        ["my string"],
        {},
    )
    assert nobuild_parser.get_args(parser.parse("model fakefield 'my string'")) == (
        ["my string"],
        {},
    )

    assert nobuild_parser.get_args(
        parser.parse("model fakefield \"my string\" 'my string'")
    ) == (["my string"] * 2, {})
    assert nobuild_parser.get_args(
        parser.parse("model fakefield 'my string' \"my string\"")
    ) == (["my string"] * 2, {})

    assert nobuild_parser.get_args(parser.parse("model fakefield \"'my string'\"")) == (
        ["'my string'"],
        {},
    )
    assert nobuild_parser.get_args(parser.parse("model fakefield '\"my string\"'")) == (
        ['"my string"'],
        {},
    )


def test_strings_cannot_have_newlines(parser, nobuild_parser):
    """Test that strings cannot contain newline characters."""
    with pytest.raises(KatParserError, match=r"\""):
        parser.parse('model fakefield "my \nstring"')
    with pytest.raises(KatParserError, match=r"\""):
        parser.parse('model fakefield "my \n\rstring"')
    with pytest.raises(KatParserError, match=r"\""):
        parser.parse('model fakefield "my \r\nstring"')
    with pytest.raises(KatParserError, match=r"\""):
        parser.parse('model fakefield "\n\nmy\r\n\r \n \r \r\nstr\n\ring\n\r"')
