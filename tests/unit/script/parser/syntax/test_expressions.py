"""Kat file parser expression syntax tests.

These are tests of the expression syntax only, not the evaluated values. For value tests, see
`unit/script/parser/test_expressions.py`.
"""

import pytest
from finesse.element import FUNCTIONS, CONSTANTS, Constant


def _test_number(fake_parser, parser, text_to_parse, expected):
    fake_parser.assert_first_arg_equals(
        parser.parse(f"model fakefield {text_to_parse}"),
        expected,
        evaluate=True,  # Call eval() on expressions.
    )


def test_unary_integers(parser, nobuild_parser):
    """Test that unary operations with integers are correctly parsed."""
    _test_number(nobuild_parser, parser, "+0", 0)
    _test_number(nobuild_parser, parser, "-0", 0)
    _test_number(nobuild_parser, parser, "+15", 15)
    _test_number(nobuild_parser, parser, "-15", -15)
    _test_number(nobuild_parser, parser, "+50505", 50505)
    _test_number(nobuild_parser, parser, "-50505", -50505)


def test_unary_floats(parser, nobuild_parser):
    """Test that unary operations with floats are correctly parsed."""
    _test_number(nobuild_parser, parser, "+0.", 0)
    _test_number(nobuild_parser, parser, "-0.", 0)
    _test_number(nobuild_parser, parser, "+0.0", 0)
    _test_number(nobuild_parser, parser, "-0.0", 0)
    _test_number(nobuild_parser, parser, "+50505.0112", 50505.0112)
    _test_number(nobuild_parser, parser, "-50505.0112", -50505.0112)

    # Scientific.
    _test_number(nobuild_parser, parser, "+0.e7", 0e7)
    _test_number(nobuild_parser, parser, "+0.0e7", 0e7)
    _test_number(nobuild_parser, parser, "-0.e7", 0e7)
    _test_number(nobuild_parser, parser, "-0.0e7", 0e7)
    _test_number(nobuild_parser, parser, "+1.23e7", 1.23e7)
    _test_number(nobuild_parser, parser, "+1.23e+7", 1.23e7)
    _test_number(nobuild_parser, parser, "+1.23e-7", 1.23e-7)
    _test_number(nobuild_parser, parser, "-1.23e7", -1.23e7)
    _test_number(nobuild_parser, parser, "-1.23e+7", -1.23e7)
    _test_number(nobuild_parser, parser, "-1.23e-7", -1.23e-7)

    # Infinities.
    _test_number(nobuild_parser, parser, "+inf", float("inf"))
    _test_number(nobuild_parser, parser, "-inf", float("-inf"))


def test_unary_imaginary(parser, nobuild_parser):
    """Test that unary operations with imaginary numbers are correctly parsed."""
    _test_number(nobuild_parser, parser, "+0j", 0j)
    _test_number(nobuild_parser, parser, "+0.j", 0j)
    _test_number(nobuild_parser, parser, "+0.0j", 0j)
    _test_number(nobuild_parser, parser, "-0j", 0j)
    _test_number(nobuild_parser, parser, "-0.j", 0j)
    _test_number(nobuild_parser, parser, "-0.0j", 0j)
    _test_number(nobuild_parser, parser, "+1.32j", 1.32j)
    _test_number(nobuild_parser, parser, "-1.32j", -1.32j)

    # Scientific.
    _test_number(nobuild_parser, parser, "+0e7j", 0e7j)
    _test_number(nobuild_parser, parser, "+0.e7j", 0e7j)
    _test_number(nobuild_parser, parser, "+0.0e7j", 0e7j)
    _test_number(nobuild_parser, parser, "-0e7j", 0e7j)
    _test_number(nobuild_parser, parser, "-0.e7j", 0e7j)
    _test_number(nobuild_parser, parser, "-0.0e7j", 0e7j)
    _test_number(nobuild_parser, parser, "+1.23e7j", 1.23e7j)
    _test_number(nobuild_parser, parser, "+1.23e+7j", 1.23e7j)
    _test_number(nobuild_parser, parser, "+1.23e-7j", 1.23e-7j)
    _test_number(nobuild_parser, parser, "-1.23e7j", -1.23e7j)
    _test_number(nobuild_parser, parser, "-1.23e+7j", -1.23e7j)
    _test_number(nobuild_parser, parser, "-1.23e-7j", -1.23e-7j)

    # Infinities.
    _test_number(nobuild_parser, parser, "+infj", complex("infj"))
    _test_number(nobuild_parser, parser, "-infj", complex("-infj"))


def test_unary_complex(parser, nobuild_parser):
    """Test that unary operations with complex numbers are correctly parsed."""
    _test_number(nobuild_parser, parser, "+0+0j", 0 + 0j)
    _test_number(nobuild_parser, parser, "+0-0j", 0 - 0j)
    _test_number(nobuild_parser, parser, "+0+1.23j", 0 + 1.23j)
    _test_number(nobuild_parser, parser, "+0-1.23j", 0 - 1.23j)
    _test_number(nobuild_parser, parser, "+0.+0j", 0 + 0j)
    _test_number(nobuild_parser, parser, "+0.-0j", 0 - 0j)
    _test_number(nobuild_parser, parser, "+0.+1.23j", 0 + 1.23j)
    _test_number(nobuild_parser, parser, "+0.-1.23j", 0 - 1.23j)
    _test_number(nobuild_parser, parser, "+0.0+0j", 0 + 0j)
    _test_number(nobuild_parser, parser, "+0.0-0j", 0 - 0j)
    _test_number(nobuild_parser, parser, "+0.0+1.23j", 0 + 1.23j)
    _test_number(nobuild_parser, parser, "+0.0-1.23j", 0 - 1.23j)
    _test_number(nobuild_parser, parser, "-0+0j", -0 + 0j)
    _test_number(nobuild_parser, parser, "-0-0j", -0 - 0j)
    _test_number(nobuild_parser, parser, "-0+1.23j", -0 + 1.23j)
    _test_number(nobuild_parser, parser, "-0-1.23j", -0 - 1.23j)
    _test_number(nobuild_parser, parser, "-0.+0j", -0 + 0j)
    _test_number(nobuild_parser, parser, "-0.-0j", -0 - 0j)
    _test_number(nobuild_parser, parser, "-0.+1.23j", -0 + 1.23j)
    _test_number(nobuild_parser, parser, "-0.-1.23j", -0 - 1.23j)
    _test_number(nobuild_parser, parser, "-0.0+0j", -0 + 0j)
    _test_number(nobuild_parser, parser, "-0.0-0j", -0 - 0j)
    _test_number(nobuild_parser, parser, "-0.0+1.23j", -0 + 1.23j)
    _test_number(nobuild_parser, parser, "-0.0-1.23j", -0 - 1.23j)
    _test_number(nobuild_parser, parser, "+1.23+10j", 1.23 + 10j)
    _test_number(nobuild_parser, parser, "+1.23-10j", 1.23 - 10j)
    _test_number(nobuild_parser, parser, "+1.23+1.23j", 1.23 + 1.23j)
    _test_number(nobuild_parser, parser, "+1.23-1.23j", 1.23 - 1.23j)
    _test_number(nobuild_parser, parser, "-1.23+10j", -1.23 + 10j)
    _test_number(nobuild_parser, parser, "-1.23-10j", -1.23 - 10j)
    _test_number(nobuild_parser, parser, "-1.23+1.23j", -1.23 + 1.23j)
    _test_number(nobuild_parser, parser, "-1.23-1.23j", -1.23 - 1.23j)

    # Scientific.
    _test_number(nobuild_parser, parser, "+1.23e7+10j", 1.23e7 + 10j)
    _test_number(nobuild_parser, parser, "+1.23e+7+10j", 1.23e7 + 10j)
    _test_number(nobuild_parser, parser, "+1.23e-7+10j", 1.23e-7 + 10j)
    _test_number(nobuild_parser, parser, "+1.23e7-10j", 1.23e7 - 10j)
    _test_number(nobuild_parser, parser, "+1.23e+7-10j", 1.23e7 - 10j)
    _test_number(nobuild_parser, parser, "+1.23e-7-10j", 1.23e-7 - 10j)
    _test_number(nobuild_parser, parser, "+1.23e7+1.23j", 1.23e7 + 1.23j)
    _test_number(nobuild_parser, parser, "+1.23e+7+1.23j", 1.23e7 + 1.23j)
    _test_number(nobuild_parser, parser, "+1.23e-7+1.23j", 1.23e-7 + 1.23j)
    _test_number(nobuild_parser, parser, "+1.23e7-1.23j", 1.23e7 - 1.23j)
    _test_number(nobuild_parser, parser, "+1.23e+7-1.23j", 1.23e7 - 1.23j)
    _test_number(nobuild_parser, parser, "+1.23e-7-1.23j", 1.23e-7 - 1.23j)
    _test_number(nobuild_parser, parser, "-1.23e7+10j", -1.23e7 + 10j)
    _test_number(nobuild_parser, parser, "-1.23e+7+10j", -1.23e7 + 10j)
    _test_number(nobuild_parser, parser, "-1.23e-7+10j", -1.23e-7 + 10j)
    _test_number(nobuild_parser, parser, "-1.23e7-10j", -1.23e7 - 10j)
    _test_number(nobuild_parser, parser, "-1.23e+7-10j", -1.23e7 - 10j)
    _test_number(nobuild_parser, parser, "-1.23e-7-10j", -1.23e-7 - 10j)
    _test_number(nobuild_parser, parser, "-1.23e7+1.23j", -1.23e7 + 1.23j)
    _test_number(nobuild_parser, parser, "-1.23e+7+1.23j", -1.23e7 + 1.23j)
    _test_number(nobuild_parser, parser, "-1.23e-7+1.23j", -1.23e-7 + 1.23j)
    _test_number(nobuild_parser, parser, "-1.23e7-1.23j", -1.23e7 - 1.23j)
    _test_number(nobuild_parser, parser, "-1.23e+7-1.23j", -1.23e7 - 1.23j)
    _test_number(nobuild_parser, parser, "-1.23e-7-1.23j", -1.23e-7 - 1.23j)

    # Infinities.
    _test_number(nobuild_parser, parser, "+1.23+infj", complex("1.23+infj"))
    _test_number(nobuild_parser, parser, "+1.23-infj", complex("1.23-infj"))
    _test_number(nobuild_parser, parser, "-1.23+infj", complex("-1.23+infj"))
    _test_number(nobuild_parser, parser, "-1.23-infj", complex("-1.23-infj"))
    _test_number(nobuild_parser, parser, "+inf+infj", complex("inf+infj"))
    _test_number(nobuild_parser, parser, "+inf-infj", complex("inf-infj"))
    _test_number(nobuild_parser, parser, "-inf+infj", complex("-inf+infj"))
    _test_number(nobuild_parser, parser, "-inf-infj", complex("-inf-infj"))

    # Infinities with scientific.
    _test_number(nobuild_parser, parser, "+1.23e7+infj", complex("1.23e7+infj"))
    _test_number(nobuild_parser, parser, "+1.23e7-infj", complex("1.23e7-infj"))
    _test_number(nobuild_parser, parser, "+1.23e+7+infj", complex("1.23e7+infj"))
    _test_number(nobuild_parser, parser, "+1.23e+7-infj", complex("1.23e7-infj"))
    _test_number(nobuild_parser, parser, "+1.23e-7+infj", complex("1.23e-7+infj"))
    _test_number(nobuild_parser, parser, "+1.23e-7-infj", complex("1.23e-7-infj"))
    _test_number(nobuild_parser, parser, "-1.23e7+infj", complex("-1.23e7+infj"))
    _test_number(nobuild_parser, parser, "-1.23e7-infj", complex("-1.23e7-infj"))
    _test_number(nobuild_parser, parser, "-1.23e+7+infj", complex("-1.23e7+infj"))
    _test_number(nobuild_parser, parser, "-1.23e+7-infj", complex("-1.23e7-infj"))
    _test_number(nobuild_parser, parser, "-1.23e-7+infj", complex("-1.23e-7+infj"))
    _test_number(nobuild_parser, parser, "-1.23e-7-infj", complex("-1.23e-7-infj"))
    _test_number(nobuild_parser, parser, "+inf+1.23e7j", complex("inf+1.23e7j"))
    _test_number(nobuild_parser, parser, "+inf-1.23e7j", complex("inf-1.23e7j"))
    _test_number(nobuild_parser, parser, "+inf+1.23e+7j", complex("inf+1.23e7j"))
    _test_number(nobuild_parser, parser, "+inf-1.23e+7j", complex("inf-1.23e7j"))
    _test_number(nobuild_parser, parser, "+inf+1.23e-7j", complex("inf+1.23e-7j"))
    _test_number(nobuild_parser, parser, "+inf-1.23e-7j", complex("inf-1.23e-7j"))
    _test_number(nobuild_parser, parser, "-inf+1.23e7j", complex("-inf+1.23e7j"))
    _test_number(nobuild_parser, parser, "-inf-1.23e7j", complex("-inf-1.23e7j"))
    _test_number(nobuild_parser, parser, "-inf+1.23e+7j", complex("-inf+1.23e7j"))
    _test_number(nobuild_parser, parser, "-inf-1.23e+7j", complex("-inf-1.23e7j"))
    _test_number(nobuild_parser, parser, "-inf+1.23e-7j", complex("-inf+1.23e-7j"))
    _test_number(nobuild_parser, parser, "-inf-1.23e-7j", complex("-inf-1.23e-7j"))


def test_complex(parser, nobuild_parser):
    """Test that complex numbers are correctly parsed."""
    _test_number(nobuild_parser, parser, "0+0j", 0 + 0j)
    _test_number(nobuild_parser, parser, "0-0j", 0 - 0j)
    _test_number(nobuild_parser, parser, "0+1.23j", 0 + 1.23j)
    _test_number(nobuild_parser, parser, "0-1.23j", 0 - 1.23j)
    _test_number(nobuild_parser, parser, "0.+0j", 0 + 0j)
    _test_number(nobuild_parser, parser, "0.-0j", 0 - 0j)
    _test_number(nobuild_parser, parser, "0.+1.23j", 0 + 1.23j)
    _test_number(nobuild_parser, parser, "0.-1.23j", 0 - 1.23j)
    _test_number(nobuild_parser, parser, "0.0+0j", 0 + 0j)
    _test_number(nobuild_parser, parser, "0.0-0j", 0 - 0j)
    _test_number(nobuild_parser, parser, "0.0+1.23j", 0 + 1.23j)
    _test_number(nobuild_parser, parser, "0.0-1.23j", 0 - 1.23j)
    _test_number(nobuild_parser, parser, "1.23+10j", 1.23 + 10j)
    _test_number(nobuild_parser, parser, "1.23-10j", 1.23 - 10j)
    _test_number(nobuild_parser, parser, "1.23+1.23j", 1.23 + 1.23j)
    _test_number(nobuild_parser, parser, "1.23-1.23j", 1.23 - 1.23j)

    # Scientific.
    _test_number(nobuild_parser, parser, "1.23e7+10j", 1.23e7 + 10j)
    _test_number(nobuild_parser, parser, "1.23e+7+10j", 1.23e7 + 10j)
    _test_number(nobuild_parser, parser, "1.23e-7+10j", 1.23e-7 + 10j)
    _test_number(nobuild_parser, parser, "1.23e7-10j", 1.23e7 - 10j)
    _test_number(nobuild_parser, parser, "1.23e+7-10j", 1.23e7 - 10j)
    _test_number(nobuild_parser, parser, "1.23e-7-10j", 1.23e-7 - 10j)
    _test_number(nobuild_parser, parser, "1.23e7+1.23j", 1.23e7 + 1.23j)
    _test_number(nobuild_parser, parser, "1.23e+7+1.23j", 1.23e7 + 1.23j)
    _test_number(nobuild_parser, parser, "1.23e-7+1.23j", 1.23e-7 + 1.23j)
    _test_number(nobuild_parser, parser, "1.23e7-1.23j", 1.23e7 - 1.23j)
    _test_number(nobuild_parser, parser, "1.23e+7-1.23j", 1.23e7 - 1.23j)
    _test_number(nobuild_parser, parser, "1.23e-7-1.23j", 1.23e-7 - 1.23j)

    _test_number(nobuild_parser, parser, "1.23e7+10j", 1.23e7 + 10j)
    _test_number(nobuild_parser, parser, "1.23e+7+10j", 1.23e7 + 10j)
    _test_number(nobuild_parser, parser, "1.23e-7+10j", 1.23e-7 + 10j)
    _test_number(nobuild_parser, parser, "1.23e7-10j", 1.23e7 - 10j)
    _test_number(nobuild_parser, parser, "1.23e+7-10j", 1.23e7 - 10j)
    _test_number(nobuild_parser, parser, "1.23e-7-10j", 1.23e-7 - 10j)
    _test_number(nobuild_parser, parser, "1.23e7+1.23j", 1.23e7 + 1.23j)
    _test_number(nobuild_parser, parser, "1.23e+7+1.23j", 1.23e7 + 1.23j)
    _test_number(nobuild_parser, parser, "1.23e-7+1.23j", 1.23e-7 + 1.23j)
    _test_number(nobuild_parser, parser, "1.23e7-1.23j", 1.23e7 - 1.23j)
    _test_number(nobuild_parser, parser, "1.23e+7-1.23j", 1.23e7 - 1.23j)
    _test_number(nobuild_parser, parser, "1.23e-7-1.23j", 1.23e-7 - 1.23j)

    # Infinities.
    _test_number(nobuild_parser, parser, "1.23+infj", complex("1.23+infj"))
    _test_number(nobuild_parser, parser, "1.23-infj", complex("1.23-infj"))
    _test_number(nobuild_parser, parser, "inf+infj", complex("inf+infj"))
    _test_number(nobuild_parser, parser, "inf-infj", complex("inf-infj"))

    # Infinities with scientific.
    _test_number(nobuild_parser, parser, "1.23e7+infj", complex("1.23e7+infj"))
    _test_number(nobuild_parser, parser, "1.23e7-infj", complex("1.23e7-infj"))
    _test_number(nobuild_parser, parser, "1.23e+7+infj", complex("1.23e7+infj"))
    _test_number(nobuild_parser, parser, "1.23e+7-infj", complex("1.23e7-infj"))
    _test_number(nobuild_parser, parser, "1.23e-7+infj", complex("1.23e-7+infj"))
    _test_number(nobuild_parser, parser, "1.23e-7-infj", complex("1.23e-7-infj"))
    _test_number(nobuild_parser, parser, "inf+1.23e7j", complex("inf+1.23e7j"))
    _test_number(nobuild_parser, parser, "inf-1.23e7j", complex("inf-1.23e7j"))
    _test_number(nobuild_parser, parser, "inf+1.23e+7j", complex("inf+1.23e7j"))
    _test_number(nobuild_parser, parser, "inf-1.23e+7j", complex("inf-1.23e7j"))
    _test_number(nobuild_parser, parser, "inf+1.23e-7j", complex("inf+1.23e-7j"))
    _test_number(nobuild_parser, parser, "inf-1.23e-7j", complex("inf-1.23e-7j"))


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
    nobuild_parser.assert_first_arg_equals(
        parser.parse(f"model fakefield {expression}"), expected, evaluate=True
    )


def test_expression_param_list_disambiguation(parser, nobuild_parser):
    """Test expressions as the first parameter that could be mistaken for the parameter list.

    Ensure that a bracketed expression in the place where a bracketed parameter list would go
    still parses as an expression where appropriate.

    See #105.
    """
    # The presence of the operator in the middle makes these expressions, not separate parameters.
    nobuild_parser.assert_first_arg_equals(
        parser.parse("model fakefield (5+-5)"), 0, evaluate=True
    )
    nobuild_parser.assert_first_arg_equals(
        parser.parse("model fakefield (5--5)"), 10, evaluate=True
    )
    nobuild_parser.assert_first_arg_equals(
        parser.parse("model fakefield (5*-5)"), -25, evaluate=True
    )
    nobuild_parser.assert_first_arg_equals(
        parser.parse("model fakefield (5/-5)"), -1, evaluate=True
    )
    nobuild_parser.assert_first_arg_equals(
        parser.parse("model fakefield (5//-5)"), -1, evaluate=True
    )
    nobuild_parser.assert_first_arg_equals(
        parser.parse("model fakefield (5**-5)"), 0.00032, evaluate=True
    )

    # The unary operators - and + immediately next to their numbers make these evaluate as numbers,
    # and not expressions, so these become parameter lists.
    args, kwargs = nobuild_parser.get_args(parser.parse("model fakefield (5 -5)"))
    assert nobuild_parser.get_args(parser.parse("model fakefield (5 -5)")) == (
        [5, -5],
        {},
    )
