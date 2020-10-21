"""Expression katification unit tests."""

import pytest
from finesse.symbols import FUNCTIONS, CONSTANTS
from finesse.components import Laser

# Functions by argument.
SINGLE_FUNCS = (
    "abs",
    "neg",
    "pos",
    "conj",
    "real",
    "imag",
    "exp",
    "sin",
    "arcsin",
    "cos",
    "arccos",
    "tan",
    "sqrt",
    "radians",
)
DOUBLE_FUNCS = ("arctan2",)


@pytest.mark.parametrize("func", SINGLE_FUNCS)
def test_single_argument_function_expressions(mock_katspec_instance, func):
    """Test single argument function expression katification."""
    assert mock_katspec_instance.katify_value(FUNCTIONS[func](10)) == f"{func}(10)"
    assert mock_katspec_instance.katify_value(FUNCTIONS[func](-10)) == f"{func}(-10)"
    assert (
        mock_katspec_instance.katify_value(FUNCTIONS[func](1.234)) == f"{func}(1.234)"
    )
    assert (
        mock_katspec_instance.katify_value(FUNCTIONS[func](-1.234)) == f"{func}(-1.234)"
    )
    assert (
        mock_katspec_instance.katify_value(FUNCTIONS[func](CONSTANTS["pi"]))
        == f"{func}(pi)"
    )
    assert (
        mock_katspec_instance.katify_value(FUNCTIONS[func](2 * CONSTANTS["pi"]))
        == f"{func}((2*pi))"
    )
    assert (
        mock_katspec_instance.katify_value(FUNCTIONS[func](2.1234 * CONSTANTS["pi"]))
        == f"{func}((2.1234*pi))"
    )
    assert (
        mock_katspec_instance.katify_value(
            FUNCTIONS[func](2.1234 * CONSTANTS["pi"] * 1.234)
        )
        == f"{func}(((2.1234*pi)*1.234))"
    )


@pytest.mark.parametrize("func", DOUBLE_FUNCS)
def test_double_argument_function_expressions(mock_katspec_instance, func):
    """Test double argument function expression katification."""
    assert (
        mock_katspec_instance.katify_value(FUNCTIONS[func](10, 100))
        == f"{func}(10, 100)"
    )
    assert (
        mock_katspec_instance.katify_value(FUNCTIONS[func](-10, 100))
        == f"{func}(-10, 100)"
    )
    assert (
        mock_katspec_instance.katify_value(FUNCTIONS[func](1.234, 0))
        == f"{func}(1.234, 0)"
    )
    assert (
        mock_katspec_instance.katify_value(FUNCTIONS[func](0, -1.234))
        == f"{func}(0, -1.234)"
    )
    assert (
        mock_katspec_instance.katify_value(
            FUNCTIONS[func](CONSTANTS["pi"], CONSTANTS["c"])
        )
        == f"{func}(pi, c)"
    )
    assert (
        mock_katspec_instance.katify_value(FUNCTIONS[func](2 * CONSTANTS["pi"], 0.5))
        == f"{func}((2*pi), 0.5)"
    )
    assert (
        mock_katspec_instance.katify_value(
            FUNCTIONS[func](2.1234 * CONSTANTS["pi"], 0.1)
        )
        == f"{func}((2.1234*pi), 0.1)"
    )
    assert (
        mock_katspec_instance.katify_value(
            FUNCTIONS[func](2.1234 * CONSTANTS["pi"] * 1.234, CONSTANTS["pi"])
        )
        == f"{func}(((2.1234*pi)*1.234), pi)"
    )


def test_expressions_with_references(mock_katspec_instance):
    """Test expression with reference katification."""
    l1 = Laser("l1", P=3.141)
    l2 = Laser("l2", P=6.282)

    assert mock_katspec_instance.katify_value(l1.P.ref) == f"&l1.P"
    assert mock_katspec_instance.katify_value(2 * l1.P.ref) == f"(2*&l1.P)"
    assert mock_katspec_instance.katify_value(3.141 // l1.P.ref) == f"(3.141//&l1.P)"
    assert (
        mock_katspec_instance.katify_value(-10.5 * CONSTANTS["c"] - l1.P.ref * l2.P.ref)
        == f"((-10.5*c)-(&l1.P*&l2.P))"
    )
