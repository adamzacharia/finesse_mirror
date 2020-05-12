"""Kat file parser parameter parsing unit tests."""

import pytest
from finesse.script import KatParserError
from finesse.script.spec import KatSpec


def test_multi_line_on_single_line(parser, mock_parser_fakebuild):
    """Test multi-line parameters work on single lines too."""
    assert mock_parser_fakebuild.get_args(parser.parse("model fakefield (1 0)")) == (
        [1, 0],
        {},
    )

    assert mock_parser_fakebuild.get_args(
        parser.parse("model fakefield (1 phase=0 f=10)")
    ) == ([1], {"phase": 0, "f": 10})


def test_positional_parameters_only(parser, mock_parser_fakebuild):
    """Test positional parameters only, i.e. Finesse 2 style."""
    assert mock_parser_fakebuild.get_args(parser.parse("model fakefield 1 0")) == (
        [1, 0],
        {},
    )

    assert mock_parser_fakebuild.get_args(
        parser.parse("model fakefield 1 2 3 4 5 6 7 8 9 10")
    ) == ([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], {})

    assert mock_parser_fakebuild.get_args(
        parser.parse("model fakefield 1 'string' [1, 2, 3]")
    ) == ([1, "string", [1, 2, 3]], {})


def test_keyword_parameters_only(parser, mock_parser_fakebuild):
    """Test keyword parameters only."""
    assert mock_parser_fakebuild.get_args(parser.parse("model fakefield P=1")) == (
        [],
        {"P": 1},
    )

    assert mock_parser_fakebuild.get_args(
        parser.parse("model fakefield P=1 phase=2")
    ) == ([], {"P": 1, "phase": 2})


def test_positional_and_keyword_parameters(parser, mock_parser_fakebuild):
    """Test both positional and keyword parameters."""
    assert mock_parser_fakebuild.get_args(
        parser.parse("model fakefield 1 2 P=1 phase=2")
    ) == ([1, 2], {"P": 1, "phase": 2})


def test_positional_after_keyword_args_invalid(parser, mock_parser_fakebuild):
    """Test that specifying a positional argument after a keyword argument is invalid."""
    with pytest.raises(KatParserError):
        parser.parse("model fakefield 1 f=1 0")
    with pytest.raises(KatParserError):
        parser.parse("model fakefield 1 f=1 'str'")


def test_boolean(parser, mock_parser_fakebuild):
    """Test that boolean parameters are correctly parsed."""
    assert mock_parser_fakebuild.get_args(parser.parse("model fakefield true")) == (
        [True],
        {},
    )
    assert mock_parser_fakebuild.get_args(parser.parse("model fakefield false")) == (
        [False],
        {},
    )
    assert mock_parser_fakebuild.get_args(parser.parse("model fakefield P=true")) == (
        [],
        {"P": True},
    )
    assert mock_parser_fakebuild.get_args(parser.parse("model fakefield P=false")) == (
        [],
        {"P": False},
    )


def test_boolean_invalid(parser, mock_parser_fakebuild):
    """Test that invalid boolean parameters are not parsed as boolean."""
    assert mock_parser_fakebuild.get_args(parser.parse('model fakefield "true"')) != (
        [True],
        {},
    )
    assert mock_parser_fakebuild.get_args(parser.parse('model fakefield "false"')) != (
        [False],
        {},
    )
    assert mock_parser_fakebuild.get_args(parser.parse("model fakefield True")) != (
        [True],
        {},
    )
    assert mock_parser_fakebuild.get_args(parser.parse("model fakefield False")) != (
        [False],
        {},
    )
    assert mock_parser_fakebuild.get_args(parser.parse("model fakefield trUE")) != (
        [True],
        {},
    )
    assert mock_parser_fakebuild.get_args(parser.parse("model fakefield falSE")) != (
        [False],
        {},
    )


def test_reserved_keyword_as_keyword_argument_key(parser, mock_parser_fakebuild):
    """Test that keywords can be used as keyword argument keys.

    https://chat.ligo.org/ligo/pl/u4bwwuxknfra8rnjuwrrxzz5do
    """
    # x should be a reserved keyword.
    assert "x" in KatSpec().keywords
    assert mock_parser_fakebuild.get_args(parser.parse("model fakefield x=1")) == (
        [],
        {"x": 1},
    )
