"""Kat file parser expression syntax tests.

These are tests of the expression syntax only, not the evaluated values. For value tests, see
`unit/script/parser/test_expressions.py`.
"""

import pytest
from finesse.script import KatParserError
from finesse.element import CONSTANTS
from ...data import (
    UNARY_INTEGERS,
    UNARY_FLOATS,
    UNARY_IMAGINARIES,
    UNARY_COMPLEX,
    COMPLEX,
    NUMBER_EXPRESSIONS,
    FUNCTION_EXPRESSIONS,
    PARENTHESISED_EXPRESSIONS,
)


@pytest.mark.parametrize(
    "number,expected",
    (
        UNARY_INTEGERS
        + UNARY_FLOATS
        + UNARY_IMAGINARIES
        + UNARY_COMPLEX
        + COMPLEX
        + tuple(CONSTANTS.items())
        + NUMBER_EXPRESSIONS
        + FUNCTION_EXPRESSIONS
    ),
)
def test_expressions(syntax_parser, number, expected):
    result = syntax_parser.parse(f"model fakefield {number}")
    assert result["fakefield"].args[0] == expected


@pytest.mark.parametrize(
    "expression,message",
    (
        ("cos", r"unexpected newline"),
        ("cos()", r"unexpected token '\)'"),
        ("cos( )", r"unexpected token '\)'"),
    ),
)
def test_expressions_with_empty_functions_invalid(syntax_parser, expression, message):
    """Test that functions without values are invalid."""
    with pytest.raises(KatParserError, match=message):
        syntax_parser.parse(f"model fakefield {expression}")


@pytest.mark.parametrize(
    "string,expected", (("-5 -5 -5", [-5, -5, -5]), ("-5 +5 -5 +5", [-5, +5, -5, +5]))
)
def test_expressions_with_unary_operators(syntax_parser, string, expected):
    """Test expressions with unary operators are correctly parsed."""
    result = syntax_parser.parse(f"model fakefield {string}")
    assert result["fakefield"].args == expected


@pytest.mark.parametrize("expression,expected", PARENTHESISED_EXPRESSIONS)
def test_expression_precedence(syntax_parser, expression, expected):
    """Test that expression precedence is respected by the parser."""
    result = syntax_parser.parse(f"model fakefield {expression}")
    value = result["fakefield"].args[0]

    # We have to evaluate to see the results of precedence.
    value = value.eval()

    assert value == expected


@pytest.mark.parametrize("expression,expected", NUMBER_EXPRESSIONS)
def test_expression_param_list_disambiguation(syntax_parser, expression, expected):
    """Test expressions as the first parameter that could be mistaken for the parameter list.

    Ensure that a bracketed expression in the place where a bracketed parameter list would go
    still parses as an expression where appropriate.

    See #105.
    """
    result = syntax_parser.parse(
        f"""
        model fakefield (
            {expression}
        )
    """
    )
    assert result["fakefield"].args[0] == expected


def test_expression_param_list_disambiguation__unary(syntax_parser):
    """Test expressions as the first parameter that could be mistaken for the parameter list.

    Ensure that a bracketed expression in the place where a bracketed parameter list would go
    still parses as an expression where appropriate.

    See #105.
    """
    # The unary operators - and + immediately next to their numbers make these evaluate as numbers,
    # and not expressions, so these become parameter lists.
    result = syntax_parser.parse(
        f"""
        model fakefield (
            5 -5
        )
    """
    )
    assert result["fakefield"].args == [5, -5]
