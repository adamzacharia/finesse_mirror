"""Kat file parser whitespace syntax tests."""

import pytest
from finesse.script import KatParserError
from ...data import PARENTHESISED_EXPRESSIONS


def test_whitespace_doesnt_matter__single_line(syntax_parser):
    """Test single-line whitespace doesn't matter."""
    result = syntax_parser.parse("   model   fakefield        1   0    ")
    assert result["fakefield"].args == [1, 0]
    assert result["fakefield"].kwargs == {}

    result = syntax_parser.parse("   model   fakefield        1   key1=5 key2=6    ")
    assert result["fakefield"].args == [1]
    assert result["fakefield"].kwargs == {"key1": 5, "key2": 6}


def test_whitespace_doesnt_matter__multi_line(syntax_parser):
    """Test multi-line whitespace inside parentheses doesn't matter."""
    result = syntax_parser.parse(
        """
            model fakefield (
            1
            0
        )
                """
    )

    assert result["fakefield"].args == [1, 0]
    assert result["fakefield"].kwargs == {}

    ##

    result1 = syntax_parser.parse(
        """model fakefield (
                1 0
            )"""
    )

    result2 = syntax_parser.parse("model fakefield 1 0")

    assert result1["fakefield"].args == result2["fakefield"].args
    assert result1["fakefield"].kwargs == result2["fakefield"].kwargs

    ##

    result1 = syntax_parser.parse(
        """model fakefield (


                1


                0


                    )"""
    )

    result2 = syntax_parser.parse("model fakefield 1 0")

    assert result1["fakefield"].args == result2["fakefield"].args
    assert result1["fakefield"].kwargs == result2["fakefield"].kwargs

    ##

    result1 = syntax_parser.parse(
        """model fakefield (
                    1
                0
                key1=5  key2='thing'
            )"""
    )

    result2 = syntax_parser.parse("model fakefield 1 0 key1=5 key2='thing'")

    assert result1["fakefield"].args == result2["fakefield"].args
    assert result1["fakefield"].kwargs == result2["fakefield"].kwargs


def test_whitespace_not_required_with_multi_line_opening_parentheses(syntax_parser):
    """Test whitespace is not required before the opening parentheses in multi-line mode.

    See #129.
    """
    result = syntax_parser.parse(
        """
                model fakefield(
                    1 0
                )
                """
    )

    assert result["fakefield"].args == [1, 0]
    assert result["fakefield"].kwargs == {}

    result = syntax_parser.parse(
        """
                model fakefield(
                    1
                    0
                )
                """
    )

    assert result["fakefield"].args == [1, 0]
    assert result["fakefield"].kwargs == {}


@pytest.mark.parametrize("expression,_", PARENTHESISED_EXPRESSIONS)
def test_expression_whitespace_allowed(syntax_parser, expression, _):
    """Test that whitespace is allowed in expressions."""
    # Single line mode.
    syntax_parser.parse(f"model fakefield {expression}")

    # Multi-line mode.
    syntax_parser.parse(
        f"""
        model fakefield (
            {expression}
        )
    """
    )


def test_expression_newlines_invalid(syntax_parser):
    """Test that newlines inside expressions are not allowed."""
    with pytest.raises(KatParserError, match=r"Expressions cannot span multiple lines"):
        syntax_parser.parse(
            f"""
            model fakefield (
                (
                    1+1
                )
            )
        """
        )
