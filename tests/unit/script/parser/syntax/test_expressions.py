"""Kat file parser expression syntax tests."""


import pytest
from finesse.element import FUNCTIONS, CONSTANTS, Constant


def test_expressions_with_numbers(parser, mock_parser_fakebuild):
    """Test that expressions with functions are correctly parsed."""
    assert mock_parser_fakebuild.get_args(parser.parse("model fakefield 5+5")) == (
        [Constant(5) + Constant(5)],
        {},
    )

    assert mock_parser_fakebuild.get_args(parser.parse("model fakefield 5-5")) == (
        [Constant(5) - Constant(5)],
        {},
    )

    assert mock_parser_fakebuild.get_args(parser.parse("model fakefield 5*5")) == (
        [Constant(5) * Constant(5)],
        {},
    )

    assert mock_parser_fakebuild.get_args(parser.parse("model fakefield 5/5")) == (
        [Constant(5) / Constant(5)],
        {},
    )


def test_expressions_with_constants(parser, mock_parser_fakebuild):
    """Test that expressions with functions are correctly parsed."""
    assert mock_parser_fakebuild.get_args(parser.parse("model fakefield pi")) == (
        [CONSTANTS["pi"]],
        {},
    )

    assert mock_parser_fakebuild.get_args(parser.parse("model fakefield c")) == (
        [CONSTANTS["c"]],
        {},
    )

    assert mock_parser_fakebuild.get_args(parser.parse("model fakefield pi*c")) == (
        [CONSTANTS["pi"] * CONSTANTS["c"]],
        {},
    )


def test_unary_expressions(parser, mock_parser_fakebuild):
    """Test unary expressions are correctly parsed."""
    assert mock_parser_fakebuild.get_args(parser.parse("model fakefield -5 -5 -5")) == (
        [-5, -5, -5],
        {},
    )

    assert mock_parser_fakebuild.get_args(
        parser.parse("model fakefield -5 +5 -5 +5")
    ) == ([-5, +5, -5, +5], {})


@pytest.mark.parametrize("function", FUNCTIONS)
def test_expressions_with_functions__simple(parser, mock_parser_fakebuild, function):
    """Test that simple function expressions are correctly parsed."""
    assert mock_parser_fakebuild.get_args(
        parser.parse(f"model fakefield {function}(3.141)")
    ) == ([FUNCTIONS[function](3.141)], {})


@pytest.mark.parametrize("function", FUNCTIONS)
def test_expressions_with_functions__embedded(parser, mock_parser_fakebuild, function):
    """Test that expressions containing functions and other expressions are correctly parsed."""
    assert mock_parser_fakebuild.get_args(
        parser.parse(f"model fakefield 3.141*{function}(3.141)")
    ) == ([3.141 * FUNCTIONS[function](3.141)], {})

    assert mock_parser_fakebuild.get_args(
        parser.parse(f"model fakefield -3.141*{function}(3.141)")
    ) == ([-3.141 * FUNCTIONS[function](3.141)], {})

    assert mock_parser_fakebuild.get_args(
        parser.parse(f"model fakefield -10*{function}(1.82)*{function}(3.141)")
    ) == ([-10 * FUNCTIONS[function](1.82) * FUNCTIONS[function](3.141)], {})


def test_expression_param_list_disambiguation(parser, mock_parser_fakebuild):
    """Test expressions as the first parameter that could be mistaken for the parameter list.

    Ensure that a bracketed expression in the place where a bracketed parameter list would go
    still parses as an expression where appropriate.

    See #105.
    """
    # The presence of the operator in the middle makes these expressions, not separate parameters.
    assert mock_parser_fakebuild.get_args(parser.parse("model fakefield (5 + -5)")) == (
        [Constant(5) + Constant(-5)],
        {},
    )
    assert mock_parser_fakebuild.get_args(parser.parse("model fakefield (5 - -5)")) == (
        [Constant(5) - Constant(-5)],
        {},
    )
    assert mock_parser_fakebuild.get_args(parser.parse("model fakefield (5 * -5)")) == (
        [Constant(5) * Constant(-5)],
        {},
    )
    assert mock_parser_fakebuild.get_args(parser.parse("model fakefield (5 / -5)")) == (
        [Constant(5) / Constant(-5)],
        {},
    )

    # The unary operators - and + immediately next to their numbers make these evaluate as numbers,
    # and not expressions, so these become parameter lists.
    assert mock_parser_fakebuild.get_args(parser.parse("model fakefield (5 -5)")) == (
        [5, -5],
        {},
    )
