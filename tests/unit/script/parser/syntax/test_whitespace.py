"""Kat file parser whitespace syntax tests."""

import pytest
from finesse.script import KatParserError


def test_whitespace_doesnt_matter__single_line(parser, nobuild_parser):
    """Test single-line whitespace doesn't matter."""
    assert nobuild_parser.get_args(
        parser.parse("   model   fakefield    (    1   0  )  ")
    ) == ([1, 0], {})

    assert nobuild_parser.get_args(
        parser.parse("   model   fakefield    (    1   key1=5 key2=6  )  ")
    ) == ([1], {"key1": 5, "key2": 6})


def test_whitespace_doesnt_matter__multi_line(parser, nobuild_parser):
    """Test multi-line whitespace inside parentheses doesn't matter."""
    assert (
        nobuild_parser.get_args(
            parser.parse(
                """
            model fakefield (
            1
            0
        )
            """
            )
        )
        == ([1, 0], {})
    )

    assert (
        nobuild_parser.get_args(
            parser.parse(
                """model fakefield (
                1 0
            )"""
            )
        )
        == nobuild_parser.get_args(parser.parse("model fakefield 1 0"))
    )

    assert (
        nobuild_parser.get_args(
            parser.parse(
                """model fakefield ( 1
                0
                key1=5  key2='thing'
            )"""
            )
        )
        == nobuild_parser.get_args(
            parser.parse("model fakefield 1 0 key1=5 key2='thing'")
        )
    )


def test_whitespace_not_required_with_multi_line_opening_parentheses(
    parser, nobuild_parser
):
    """Test whitespace is not required before the opening parentheses in multi-line mode.

    See #129.
    """
    assert nobuild_parser.get_args(parser.parse("model fakefield(1 0)")) == (
        [1, 0],
        {},
    )

    assert nobuild_parser.get_args(parser.parse("model fakefield( 1  0 )")) == (
        [1, 0],
        {},
    )


@pytest.mark.parametrize(
    "expression",
    (
        "(1 + 1)",
        "((1 + 1))",
        "(((1 + 1)))",
        "(1+ 1)",  # (1 +1) is not tested here because it parses to two separate parameters.
        "( 1 + 1)",
        "(1 + 1 )",
        "( 1 + 1 )",
    ),
)
def test_expression_whitespace_not_allowed__no_parentheses(
    parser, nobuild_parser, expression
):
    """Test that no whitespace is allowed in expressions (without parentheses)."""
    with pytest.raises(KatParserError, match=r"Got unexpected token ' '"):
        parser.parse(f"model fakefield {expression}")


@pytest.mark.parametrize(
    "expression",
    (
        "(1 + 1)",
        "((1 + 1))",
        "(((1 + 1)))",
        "(1+ 1)",
        "(1 +1)",
        "( 1 + 1)",
        "(1 + 1 )",
        "( 1 + 1 )",
    ),
)
def test_expression_whitespace_not_allowed__parentheses(
    parser, nobuild_parser, expression
):
    """Test that no whitespace is allowed in expressions (with parentheses)."""
    with pytest.raises(KatParserError, match=r"Got unexpected token ' '"):
        parser.parse(f"model fakefield ({expression})")
