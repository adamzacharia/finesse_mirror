"""Kat file parser whitespace syntax tests."""

import pytest
from finesse.script import KatParserError
from ...data import PARENTHESISED_EXPRESSIONS


def test_whitespace_doesnt_matter__single_line(parser, nobuild_parser):
    """Test single-line whitespace doesn't matter."""
    assert nobuild_parser.get_args(
        parser.parse("   model   fakefield        1   0    ")
    ) == ([1, 0], {})

    assert nobuild_parser.get_args(
        parser.parse("   model   fakefield        1   key1=5 key2=6    ")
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
                """model fakefield (


                1


                0


                    )"""
            )
        )
        == nobuild_parser.get_args(parser.parse("model fakefield 1 0"))
    )

    assert (
        nobuild_parser.get_args(
            parser.parse(
                """model fakefield (
                    1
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
    assert (
        nobuild_parser.get_args(
            parser.parse(
                """
                model fakefield(
                    1 0
                )
                """
            )
        )
        == ([1, 0], {},)
    )

    assert (
        nobuild_parser.get_args(
            parser.parse(
                """
                model fakefield(
                    1
                    0
                )
                """
            )
        )
        == ([1, 0], {},)
    )


@pytest.mark.parametrize("expression,_", PARENTHESISED_EXPRESSIONS)
def test_expression_whitespace_allowed(parser, nobuild_parser, expression, _):
    """Test that whitespace is allowed in expressions."""
    # Single line mode.
    parser.parse(f"model fakefield {expression}")
    # Multi-line mode.
    parser.parse(
        f"""
        model fakefield (
            {expression}
        )
    """
    )


def test_expression_newlines_invalid(parser, nobuild_parser):
    """Test that newlines inside expressions are not allowed."""
    with pytest.raises(KatParserError, match=r"Expressions cannot span multiple lines"):
        parser.parse(
            f"""
            model fakefield (
                (
                    1+1
                )
            )
        """
        )
