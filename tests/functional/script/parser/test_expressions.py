"""Kat file parser expression unit tests.

These are tests of the expression functions themselves, not their syntax. For syntax tests, see
`unit/script/parser/syntax/test_expressions.py`.
"""

import pytest
from finesse.script import KatParserError
from finesse.symbols import FUNCTIONS, CONSTANTS, Constant


def test_expressions_with_numbers(parser):
    """Test that expressions with numbers evaluate to the correct objects."""
    model = parser.parse("laser l1 3.141+3.141")
    assert model.l1.P.value == Constant(3.141) + Constant(3.141)

    model = parser.parse("laser l1 3.141-3.141")
    assert model.l1.P.value == Constant(3.141) - Constant(3.141)

    model = parser.parse("laser l1 3.141*10")
    assert model.l1.P.value == Constant(3.141) * Constant(10)

    model = parser.parse("laser l1 3.141/10")
    assert model.l1.P.value == Constant(3.141) / Constant(10)

    model = parser.parse("laser l1 3.141//10")
    assert model.l1.P.value == Constant(3.141) // Constant(10)

    model = parser.parse("laser l1 3.141**3")
    assert model.l1.P.value == Constant(3.141) ** Constant(3)


def test_expressions_with_constants(parser):
    """Test that expressions with constants evaluate to the correct objects."""
    model = parser.parse("laser l1 pi")
    assert model.l1.P.value == CONSTANTS["pi"]

    model = parser.parse("laser l1 c")
    assert model.l1.P.value == CONSTANTS["c"]


def test_expressions_with_functions__single(parser):
    """Test that expressions with single parameter functions evaluate to the correct objects."""
    model = parser.parse("laser l1 cos(0)")
    assert model.l1.P.value == FUNCTIONS["cos"](0)

    model = parser.parse("laser l1 cos(pi)")
    assert model.l1.P.value == FUNCTIONS["cos"](CONSTANTS["pi"])

    model = parser.parse("laser l1 cos(pi/2)")
    assert model.l1.P.value == FUNCTIONS["cos"](CONSTANTS["pi"] / 2)

    model = parser.parse("laser l1 cos(3*pi/2)")
    assert model.l1.P.value == FUNCTIONS["cos"](3 * CONSTANTS["pi"] / 2)

    model = parser.parse("laser l1 exp(1j*pi)")
    assert model.l1.P.value == FUNCTIONS["exp"](1j * CONSTANTS["pi"])


def test_expressions_with_functions__multiple(parser):
    """Test that expressions with multiple parameter functions evaluate to the correct objects."""
    model = parser.parse("laser l1 arctan2(0, 0)")
    assert model.l1.P.value == FUNCTIONS["arctan2"](Constant(0), Constant(0))

    model = parser.parse("laser l1 arctan2(1, 1)")
    assert model.l1.P.value == FUNCTIONS["arctan2"](Constant(1), Constant(1))

    model = parser.parse("laser l1 arctan2(pi, pi)")
    assert model.l1.P.value == FUNCTIONS["arctan2"](CONSTANTS["pi"], CONSTANTS["pi"])

    model = parser.parse("laser l1 arctan2(1.23e-5, 6.43e-7)")
    assert model.l1.P.value == FUNCTIONS["arctan2"](
        Constant(1.23e-5), Constant(6.43e-7)
    )


def test_expressions_with_nested_functions(parser):
    """Test that expressions with nested functions evaluate to the correct objects."""
    model = parser.parse("laser l1 arccos(cos(pi))")
    assert model.l1.P.value == FUNCTIONS["arccos"](FUNCTIONS["cos"](CONSTANTS["pi"]))

    model = parser.parse("laser l1 arcsin(sin(pi/2))")
    assert model.l1.P.value == FUNCTIONS["arcsin"](
        FUNCTIONS["sin"](CONSTANTS["pi"] / 2)
    )

    model = parser.parse("laser l1 (1-cos(2*8.8))/2")
    assert model.l1.P.value == (
        Constant(1) - FUNCTIONS["cos"](Constant(2) * Constant(8.8))
    ) / Constant(2)

    model = parser.parse("laser l1 cos(1.8446744073709552923592595329252523523e+19)")
    assert model.l1.P.value == FUNCTIONS["cos"](
        Constant(1.8446744073709552923592595329252523523e19)
    )


@pytest.mark.xfail(message="See !33")
def test_expressions_with_references_as_non_model_parameter_arguments_are_invalid(
    parser,
):
    """Test that non model parameter arguments cannot be expressions containing references.

    See #130.
    """
    # Positional.
    with pytest.raises(KatParserError, match=r"not expression"):
        parser.parse(
            """
            var order 2
            modulator mod1 10M 0.1 1+&order.value
            """
        )
    # Keyword.
    with pytest.raises(KatParserError, match=r"not expression"):
        parser.parse(
            """
            var order 2
            modulator mod1 10M 0.1 order=1+&order.value
            """
        )
