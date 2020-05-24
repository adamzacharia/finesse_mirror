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
)


def _test_number(fake_parser, parser, text_to_parse, expected):
    fake_parser.assert_first_arg_equals(
        parser.parse(f"model fakefield {text_to_parse}"),
        expected,
        evaluate=False,  # We want to test what object(s) the text gets parsed into.
    )


@pytest.mark.parametrize("number,expected", UNARY_INTEGERS)
def test_unary_integers(parser, nobuild_parser, number, expected):
    """Test that unary operations with integers are correctly parsed."""
    _test_number(nobuild_parser, parser, number, expected)


@pytest.mark.parametrize("number,expected", UNARY_FLOATS)
def test_unary_floats(parser, nobuild_parser, number, expected):
    """Test that unary operations with floats are correctly parsed."""
    _test_number(nobuild_parser, parser, number, expected)


@pytest.mark.parametrize("number,expected", UNARY_IMAGINARIES)
def test_unary_imaginary(parser, nobuild_parser, number, expected):
    """Test that unary operations with imaginary numbers are correctly parsed."""
    _test_number(nobuild_parser, parser, number, expected)


@pytest.mark.parametrize("number,expected", UNARY_COMPLEX)
def test_unary_complex(parser, nobuild_parser, number, expected):
    """Test that unary operations with complex numbers are correctly parsed."""
    _test_number(nobuild_parser, parser, number, expected)


@pytest.mark.parametrize("number,expected", COMPLEX)
def test_complex(parser, nobuild_parser, number, expected):
    """Test that complex numbers are correctly parsed."""
    _test_number(nobuild_parser, parser, number, expected)


@pytest.mark.parametrize("constant,expected", CONSTANTS.items())
def test_constants(parser, nobuild_parser, constant, expected):
    """Test that constants are correctly parsed."""
    _test_number(nobuild_parser, parser, constant, expected)


@pytest.mark.parametrize("expression,expected", NUMBER_EXPRESSIONS)
def test_expressions_with_numbers(parser, nobuild_parser, expression, expected):
    """Test that expressions with numbers are correctly parsed."""
    _test_number(nobuild_parser, parser, expression, expected)


@pytest.mark.parametrize("expression,expected", FUNCTION_EXPRESSIONS)
def test_expressions_with_functions(parser, nobuild_parser, expression, expected):
    """Test that function expressions are correctly parsed."""
    _test_number(nobuild_parser, parser, expression, expected)


def test_expressions_with_empty_functions_invalid(parser, nobuild_parser):
    """Test that functions without values are invalid."""
    with pytest.raises(KatParserError, match=r"unexpected newline"):
        parser.parse("model fakefield cos")

    with pytest.raises(KatParserError, match=r"unexpected token '\)'"):
        parser.parse("model fakefield cos()")

    with pytest.raises(KatParserError, match=r"unexpected token '\)'"):
        parser.parse("model fakefield cos( )")


def test_expressions_with_unary_operators(parser, nobuild_parser):
    """Test expressions with unary operators are correctly parsed."""
    assert nobuild_parser.get_args(parser.parse("model fakefield -5 -5 -5")) == (
        [-5, -5, -5],
        {},
    )

    assert nobuild_parser.get_args(parser.parse("model fakefield -5 +5 -5 +5")) == (
        [-5, +5, -5, +5],
        {},
    )


@pytest.mark.parametrize(
    "expression,expected",
    (
        # Standard precendence.
        ("2+3*4", 14),
        ("3*4+2", 14),
        ("3+5**2", 28),
        ("3*5**2", 75),
        # Bracket-enforced precendence.
        ("(3*5)**2", 225),
        ("(2+3)*4", 20),
    ),
)
def test_expression_precedence(parser, nobuild_parser, expression, expected):
    """Test that expression precedence is respected by the parser."""
    nobuild_parser.assert_first_arg_equals(
        parser.parse(f"model fakefield {expression}"), expected, evaluate=True
    )


@pytest.mark.parametrize("expression,expected", NUMBER_EXPRESSIONS)
def test_expression_param_list_disambiguation(
    parser, nobuild_parser, expression, expected
):
    """Test expressions as the first parameter that could be mistaken for the parameter list.

    Ensure that a bracketed expression in the place where a bracketed parameter list would go
    still parses as an expression where appropriate.

    See #105.
    """
    # The presence of the operator in the middle makes these expressions, not separate parameters.
    nobuild_parser.assert_first_arg_equals(
        parser.parse(
            f"""
            model fakefield (
                {expression}
            )
        """
        ),
        expected,
        evaluate=False,
    )


def test_expression_param_list_disambiguation__unary(parser, nobuild_parser):
    """Test expressions as the first parameter that could be mistaken for the parameter list.

    Ensure that a bracketed expression in the place where a bracketed parameter list would go
    still parses as an expression where appropriate.

    See #105.
    """
    # The unary operators - and + immediately next to their numbers make these evaluate as numbers,
    # and not expressions, so these become parameter lists.
    assert (
        nobuild_parser.get_args(
            parser.parse(
                """
        model fakefield (
            5 -5
        )
    """
            )
        )
        == ([5, -5], {},)
    )
