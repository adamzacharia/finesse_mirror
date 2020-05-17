"""Kat file parser expression syntax tests.

These are tests of the expression syntax only, not the evaluated values. For value tests, see
`unit/script/parser/test_expressions.py`.
"""

import pytest
from finesse.element import FUNCTIONS, CONSTANTS, Constant


def test_expressions_with_numbers(parser, nobuild_parser):
    """Test that expressions are correctly parsed."""
    assert nobuild_parser.get_args(parser.parse("model fakefield 5+5")) == (
        [Constant(5) + Constant(5)],
        {},
    )

    assert nobuild_parser.get_args(parser.parse("model fakefield 5-5")) == (
        [Constant(5) - Constant(5)],
        {},
    )

    assert nobuild_parser.get_args(parser.parse("model fakefield 5*5")) == (
        [Constant(5) * Constant(5)],
        {},
    )

    assert nobuild_parser.get_args(parser.parse("model fakefield 5/5")) == (
        [Constant(5) / Constant(5)],
        {},
    )

    assert nobuild_parser.get_args(parser.parse("model fakefield 5//5")) == (
        [Constant(5) // Constant(5)],
        {},
    )

    assert nobuild_parser.get_args(parser.parse("model fakefield 5**5")) == (
        [Constant(5) ** Constant(5)],
        {},
    )


def test_expressions_with_constants(parser, nobuild_parser):
    """Test that expressions with constants are correctly parsed."""
    assert nobuild_parser.get_args(parser.parse("model fakefield pi")) == (
        [CONSTANTS["pi"]],
        {},
    )

    assert nobuild_parser.get_args(parser.parse("model fakefield c")) == (
        [CONSTANTS["c"]],
        {},
    )

    assert nobuild_parser.get_args(parser.parse("model fakefield pi*c")) == (
        [CONSTANTS["pi"] * CONSTANTS["c"]],
        {},
    )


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


def test_expressions_with_functions__simple(parser, nobuild_parser):
    """Test that simple function expressions are correctly parsed."""
    assert nobuild_parser.get_args(parser.parse("model fakefield cos(3.141)")) == (
        [FUNCTIONS["cos"](3.141)],
        {},
    )


def test_expressions_with_functions__embedded(parser, nobuild_parser):
    """Test that expressions containing functions and other expressions are correctly parsed."""
    assert nobuild_parser.get_args(
        parser.parse("model fakefield 3.141*sin(3.141)")
    ) == ([3.141 * FUNCTIONS["sin"](3.141)], {})

    assert nobuild_parser.get_args(
        parser.parse("model fakefield -3.141*tan(3.141)")
    ) == ([-3.141 * FUNCTIONS["tan"](3.141)], {})

    assert nobuild_parser.get_args(
        parser.parse("model fakefield -10*abs(1.82)*pos(3.141)")
    ) == ([-10 * FUNCTIONS["abs"](1.82) * FUNCTIONS["pos"](3.141)], {})


def test_expressions_with_multi_param_functions(parser, nobuild_parser):
    """Test that simple function expressions are correctly parsed."""
    assert nobuild_parser.get_args(parser.parse(f"model fakefield arctan2(1, 0)")) == (
        [FUNCTIONS["arctan2"](1, 0)],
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
    args, _ = nobuild_parser.get_args(parser.parse(f"model fakefield {expression}"))

    assert args[0].eval() == expected


def test_expression_param_list_disambiguation(parser, nobuild_parser):
    """Test expressions as the first parameter that could be mistaken for the parameter list.

    Ensure that a bracketed expression in the place where a bracketed parameter list would go
    still parses as an expression where appropriate.

    See #105.
    """
    # The presence of the operator in the middle makes these expressions, not separate parameters.
    assert nobuild_parser.get_args(parser.parse("model fakefield (5 + -5)")) == (
        [Constant(5) + Constant(-5)],
        {},
    )
    assert nobuild_parser.get_args(parser.parse("model fakefield (5 - -5)")) == (
        [Constant(5) - Constant(-5)],
        {},
    )
    assert nobuild_parser.get_args(parser.parse("model fakefield (5 * -5)")) == (
        [Constant(5) * Constant(-5)],
        {},
    )
    assert nobuild_parser.get_args(parser.parse("model fakefield (5 / -5)")) == (
        [Constant(5) / Constant(-5)],
        {},
    )
    assert nobuild_parser.get_args(parser.parse("model fakefield (5 // -5)")) == (
        [Constant(5) // Constant(-5)],
        {},
    )
    assert nobuild_parser.get_args(parser.parse("model fakefield (5 ** -5)")) == (
        [Constant(5) ** Constant(-5)],
        {},
    )

    # The unary operators - and + immediately next to their numbers make these evaluate as numbers,
    # and not expressions, so these become parameter lists.
    assert nobuild_parser.get_args(parser.parse("model fakefield (5 -5)")) == (
        [5, -5],
        {},
    )
