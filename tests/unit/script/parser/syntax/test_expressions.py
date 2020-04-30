"""Kat file parser expression syntax tests."""


import math


def test_unary_expressions(parser, mock_parser_fakebuild):
    """Test unary expressions are correctly parsed."""
    assert mock_parser_fakebuild.get_args(parser.parse("model fakefield -5 -5 -5")) == (
        [-5, -5, -5],
        {},
    )

    assert mock_parser_fakebuild.get_args(
        parser.parse("model fakefield -5 +5 -5 +5")
    ) == ([-5, +5, -5, +5], {})


def test_expression_param_list_disambiguation(parser, mock_parser_fakebuild):
    """Test expressions as the first parameter that could be mistaken for the parameter list.

    Ensure that a bracketed expression in the place where a bracketed parameter list would go
    still parses as an expression where appropriate.

    See #105.
    """
    # The middle operator makes these expressions.
    assert mock_parser_fakebuild.get_args(parser.parse("model fakefield (5 + -5)")) == (
        [0],
        {},
    )
    assert mock_parser_fakebuild.get_args(parser.parse("model fakefield (5 - -5)")) == (
        [10],
        {},
    )
    assert mock_parser_fakebuild.get_args(parser.parse("model fakefield (5 * -5)")) == (
        [-25],
        {},
    )
    assert mock_parser_fakebuild.get_args(parser.parse("model fakefield (5 / -5)")) == (
        [-1],
        {},
    )

    # The unary operators - and + immediately next to their numbers make these evaluate as numbers,
    # and not expressions, so these become parameter lists.
    assert mock_parser_fakebuild.get_args(parser.parse("model fakefield (5 -5)")) == (
        [5, -5],
        {},
    )


def test_expressions_immediate_eval(parser, mock_parser_fakebuild):
    """Test that expressions that can be immediately evaluated are correctly parsed."""
    assert mock_parser_fakebuild.get_args(parser.parse("model fakefield 5*5")) == (
        [25],
        {},
    )

    assert mock_parser_fakebuild.get_args(
        parser.parse("model fakefield 3.141*cos(3.141)")
    ) == ([3.141 * math.cos(3.141)], {})

    assert mock_parser_fakebuild.get_args(
        parser.parse("model fakefield -3.141*cos(3.141)")
    ) == ([-3.141 * math.cos(3.141)], {})
