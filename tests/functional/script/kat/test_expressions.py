"""Kat builder expression unit tests.

These are tests of the expression functions themselves, not their syntax. For syntax tests, see
`unit/script/parser/syntax/test_expressions.py`.
"""

import pytest
from finesse.symbols import Constant
from ..util import (
    UNARY_OPERATORS,
    BINARY_OPERATORS,
    CONSTANTS,
    EXPRESSION_FUNCTIONS,
    dedent_multiline,
)
from .data import (
    UNARY_INTEGERS,
    UNARY_FLOATS,
    UNARY_IMAGINARIES,
    UNARY_COMPLEX,
    NUMBER_EXPRESSIONS,
    COMPLEX_NUMBER_EXPRESSIONS,
    FUNCTION_EXPRESSIONS,
    PARENTHESISED_EXPRESSIONS,
)


@pytest.mark.parametrize("operator,function", UNARY_OPERATORS.items())
def test_unary_operators(builder, operator, function):
    model = builder.build(f"laser l1 {operator}3.141")
    assert model.l1.P.value == function(Constant(3.141))


@pytest.mark.parametrize("operator,function", BINARY_OPERATORS.items())
def test_binary_operators(builder, operator, function):
    model = builder.build(f"laser l1 3.141{operator}3.141")
    assert model.l1.P.value == function(Constant(3.141), Constant(3.141))


@pytest.mark.parametrize("name,constant", CONSTANTS.items())
def test_constants(builder, name, constant):
    model = builder.build(f"laser l1 {name}")
    assert model.l1.P.value == constant


@pytest.mark.parametrize(
    "function,expected",
    (
        # Single argument.
        ("cos(0)", EXPRESSION_FUNCTIONS["cos"](0)),
        ("cos(pi)", EXPRESSION_FUNCTIONS["cos"](CONSTANTS["pi"])),
        ("cos(pi/2)", EXPRESSION_FUNCTIONS["cos"](CONSTANTS["pi"] / 2)),
        ("cos(3*pi/2)", EXPRESSION_FUNCTIONS["cos"](3 * CONSTANTS["pi"] / 2)),
        ("exp(1j*pi)", EXPRESSION_FUNCTIONS["exp"](1j * CONSTANTS["pi"])),
        (
            "cos(1.8446744073709552923592595329252523523e+19)",
            EXPRESSION_FUNCTIONS["cos"](
                Constant(1.8446744073709552923592595329252523523e19)
            ),
        ),
        # Multiple arguments.
        ("arctan2(0, 0)", EXPRESSION_FUNCTIONS["arctan2"](Constant(0), Constant(0))),
        ("arctan2(1, 1)", EXPRESSION_FUNCTIONS["arctan2"](Constant(1), Constant(1))),
        (
            "arctan2(pi, pi)",
            EXPRESSION_FUNCTIONS["arctan2"](CONSTANTS["pi"], CONSTANTS["pi"]),
        ),
        (
            "arctan2(1.23e-5, 6.43e-7)",
            EXPRESSION_FUNCTIONS["arctan2"](Constant(1.23e-5), Constant(6.43e-7)),
        ),
        # Nested functions.
        (
            "arccos(cos(pi))",
            EXPRESSION_FUNCTIONS["arccos"](
                EXPRESSION_FUNCTIONS["cos"](CONSTANTS["pi"])
            ),
        ),
        (
            "arcsin(sin(pi/2))",
            EXPRESSION_FUNCTIONS["arcsin"](
                EXPRESSION_FUNCTIONS["sin"](CONSTANTS["pi"] / 2)
            ),
        ),
        (
            "(1-cos(2*8.8))/2",
            (Constant(1) - EXPRESSION_FUNCTIONS["cos"](Constant(2) * Constant(8.8)))
            / Constant(2),
        ),
    ),
)
def test_functions(builder, function, expected):
    model = builder.build(f"laser l1 {function}")
    assert model.l1.P.value == expected


@pytest.mark.parametrize(
    "number,expected",
    (
        UNARY_INTEGERS
        + UNARY_FLOATS
        + UNARY_IMAGINARIES
        + UNARY_COMPLEX
        + tuple(CONSTANTS.items())
        + NUMBER_EXPRESSIONS
        + COMPLEX_NUMBER_EXPRESSIONS
        + FUNCTION_EXPRESSIONS
        + PARENTHESISED_EXPRESSIONS
    ),
)
def test_expressions(builder, number, expected):
    model = builder.build(f"laser l1 {number}")
    assert model.l1.P.value == expected


@pytest.mark.parametrize(
    "script,attr,expected",
    (
        (
            dedent_multiline(
                """
                var order 2
                modulator mod1 10M 0.1 1+&order.value
                """
            ),
            "mod1.order",
            3,
        ),
    ),
)
def test_expressions_with_info_parameter_arguments(builder, script, attr, expected):
    """Test that info parameter arguments can be referenced in expressions.

    See #130 and !57.
    """
    model = builder.build(script)
    assert model.reduce_get_attr(attr) == expected
