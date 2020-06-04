"""Kat file parser string syntax tests."""

import pytest
from finesse.script import KatParserError
from ...data import STRINGS


def _test_string(fake_parser, parser, text_to_parse, expected):
    fake_parser.assert_first_arg_equals(
        parser.parse(f"model fakefield {text_to_parse}"), expected
    )


@pytest.mark.parametrize("string,expected", STRINGS)
def test_strings(parser, nobuild_parser, string, expected):
    """Test that strings are correctly parsed."""
    _test_string(nobuild_parser, parser, string, expected)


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
