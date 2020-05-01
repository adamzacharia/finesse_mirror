"""Kat file parser expression unit tests.

These are tests of the expression functions themselves, not their syntax. For syntax tests, see
`syntax/test_expressions.py`.
"""

import math
from finesse import constants


def test_expressions_with_numbers(parser):
    """Test that expressions with numbers evaluate to the correct values."""
    model = parser.parse("laser l1 3.141+3.141")
    assert model.l1.P.value.eval() == 6.282

    model = parser.parse("laser l1 3.141-3.141")
    assert model.l1.P.value.eval() == 0

    model = parser.parse("laser l1 3.141*10")
    assert model.l1.P.value.eval() == 31.41

    model = parser.parse("laser l1 3.141/10")
    assert model.l1.P.value.eval() == 0.3141


def test_expressions_with_constants(parser):
    """Test that expressions with constants evaluate to the correct values."""
    model = parser.parse("laser l1 pi")
    assert model.l1.P.value.eval() == constants.PI

    model = parser.parse("laser l1 c")
    assert model.l1.P.value.eval() == constants.C_LIGHT


def test_expressions_with_functions__single(parser):
    """Test that expressions with single parameter functions evaluate to the correct values."""
    model = parser.parse("laser l1 cos(0)")
    assert model.l1.P.value.eval() == 1

    model = parser.parse("laser l1 cos(pi)")
    assert model.l1.P.value.eval() == -1

    model = parser.parse("laser l1 cos(pi/2)")
    # abs_tol required because math.isclose(anything, 0) is always False by default.
    assert math.isclose(model.l1.P.value.eval(), 0, abs_tol=1e-15)

    model = parser.parse("laser l1 cos(3*pi/2)")
    # abs_tol required because math.isclose(anything, 0) is always False by default.
    assert math.isclose(model.l1.P.value.eval(), 0, abs_tol=1e-15)

    model = parser.parse("laser l1 exp(1j * pi)")
    assert math.isclose(model.l1.P.value.eval().real, -1)


def test_expressions_with_functions__multiple(parser):
    """Test that expressions with multiple parameter functions evaluate to the correct values."""
    model = parser.parse("laser l1 arctan2(0, 0)")
    assert model.l1.P.value.eval() == 0

    model = parser.parse("laser l1 arctan2(1, 1)")
    assert model.l1.P.value.eval() == constants.PI / 4

    model = parser.parse("laser l1 arctan2(pi, pi)")
    assert model.l1.P.value.eval() == constants.PI / 4

    model = parser.parse("laser l1 arctan2(1.23e-5, 6.43e-7)")
    assert model.l1.P.value.eval() == 1.518567446860085


def test_expressions_with_nested_functions(parser):
    """Test that expressions with nested functions evaluate to the correct values."""
    model = parser.parse("laser l1 arccos(cos(pi))")
    assert model.l1.P.value.eval() == constants.PI

    model = parser.parse("laser l1 arcsin(sin(pi/2))")
    assert model.l1.P.value.eval() == constants.PI / 2

    # sin²(theta) = (1 - cos(2 theta)) / 2
    model = parser.parse("laser l1 (1 - cos(2*8.8))/2")
    assert math.isclose(model.l1.P.value.eval(), math.sin(8.8) ** 2)
