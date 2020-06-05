"""Kat file parser parameter parsing unit tests."""

import pytest
from finesse.script import KatParserError
from finesse.script.spec import KatSpec


def test_positional_parameters_only(parser, nobuild_parser):
    """Test positional parameters only, i.e. Finesse 2 style."""
    assert nobuild_parser.get_args(parser.parse("model fakefield 1 0")) == ([1, 0], {},)

    assert nobuild_parser.get_args(
        parser.parse("model fakefield 1 2 3 4 5 6 7 8 9 10")
    ) == ([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], {})

    assert nobuild_parser.get_args(
        parser.parse("model fakefield 1 'string' [1, 2, 3]")
    ) == ([1, "string", [1, 2, 3]], {})


def test_keyword_parameters_only(parser, nobuild_parser):
    """Test keyword parameters only."""
    assert nobuild_parser.get_args(parser.parse("model fakefield P=1")) == (
        [],
        {"P": 1},
    )

    assert nobuild_parser.get_args(parser.parse("model fakefield P=1 phase=2")) == (
        [],
        {"P": 1, "phase": 2},
    )


def test_positional_and_keyword_parameters(parser, nobuild_parser):
    """Test both positional and keyword parameters."""
    assert nobuild_parser.get_args(parser.parse("model fakefield 1 2 P=1 phase=2")) == (
        [1, 2],
        {"P": 1, "phase": 2},
    )


def test_positional_after_keyword_args_invalid(parser, nobuild_parser):
    """Test that specifying a positional argument after a keyword argument is invalid."""
    with pytest.raises(KatParserError):
        parser.parse("model fakefield 1 f=1 0")
    with pytest.raises(KatParserError):
        parser.parse("model fakefield 1 f=1 'str'")


def test_multi_line_and_single_line_modes_together_invalid(parser, nobuild_parser):
    """Test that specifying multi-line and single-line parameters together is invalid."""
    with pytest.raises(KatParserError):
        parser.parse(
            """
            model fakefield 1 f=1 (
                g=0
            )
            """
        )

    with pytest.raises(KatParserError):
        parser.parse(
            """
            model fakefield (
                g=0
            ) 1 f=1
            """
        )


def test_boolean(parser, nobuild_parser):
    """Test that boolean parameters are correctly parsed."""
    assert nobuild_parser.get_args(parser.parse("model fakefield true")) == (
        [True],
        {},
    )
    assert nobuild_parser.get_args(parser.parse("model fakefield false")) == (
        [False],
        {},
    )
    assert nobuild_parser.get_args(parser.parse("model fakefield P=true")) == (
        [],
        {"P": True},
    )
    assert nobuild_parser.get_args(parser.parse("model fakefield P=false")) == (
        [],
        {"P": False},
    )


def test_boolean_invalid(parser, nobuild_parser):
    """Test that invalid boolean parameters are not parsed as boolean."""
    assert nobuild_parser.get_args(parser.parse('model fakefield "true"')) != (
        [True],
        {},
    )
    assert nobuild_parser.get_args(parser.parse('model fakefield "false"')) != (
        [False],
        {},
    )
    assert nobuild_parser.get_args(parser.parse("model fakefield True")) != (
        [True],
        {},
    )
    assert nobuild_parser.get_args(parser.parse("model fakefield False")) != (
        [False],
        {},
    )
    assert nobuild_parser.get_args(parser.parse("model fakefield trUE")) != (
        [True],
        {},
    )
    assert nobuild_parser.get_args(parser.parse("model fakefield falSE")) != (
        [False],
        {},
    )


def test_reserved_keyword_as_keyword_argument_key(parser, nobuild_parser):
    """Test that keywords can be used as keyword argument keys.

    https://chat.ligo.org/ligo/pl/u4bwwuxknfra8rnjuwrrxzz5do
    """
    # x should be a reserved keyword.
    assert "x" in KatSpec().keywords
    assert nobuild_parser.get_args(parser.parse("model fakefield x=1")) == (
        [],
        {"x": 1},
    )


def test_multi_line_positional_parameters(parser, nobuild_parser):
    """Test multi-line mode positional parameters."""
    assert (
        nobuild_parser.get_args(
            parser.parse(
                """
                model fakefield (
                    1 0
                )
                """
            )
        )
        == ([1, 0], {},)
    )


def test_multi_line_keyword_parameters(parser, nobuild_parser):
    """Test multi-line mode keyword parameters."""
    assert (
        nobuild_parser.get_args(
            parser.parse(
                """
                model fakefield (
                    P=1 phase=0 f=10
                )
                """
            )
        )
        == ([], {"P": 1, "phase": 0, "f": 10})
    )


def test_multi_line_positional_and_keyword_parameters(parser, nobuild_parser):
    """Test multi-line mode positional and keyword parameters."""
    assert (
        nobuild_parser.get_args(
            parser.parse(
                """
                model fakefield (
                    1 phase=0 f=10
                )
                """
            )
        )
        == ([1], {"phase": 0, "f": 10})
    )
