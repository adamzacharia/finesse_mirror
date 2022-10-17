"""Kat compiler toolchain value tests.

This tests the parsing of directive argument values into Python.

Notes
-----

Even though some of the test data used here contain symbols, they intentionally do *not*
get parsed using Finesse symbolics since they, and the simplification that they
automatically apply, are not what's being tested here. Instead the compiler is set up to
use built-in Python math/cmath module functions. The tests of parsing of Finesse
symbolics are located at tests/functional/script/katscript/parse/test_expressions.py.

Most tests here use fake_element_noparam, a model element with a single non-model
parameter, because some values are not supported by model parameters (e.g. arrays), and,
in any case, model parameter instantiation is not what's being testing here.
"""

import pytest
import numpy as np
from finesse.parameter import float_parameter
from testutils.data import EXPRESSIONS, EXPRESSIONS_COMPLEX


# Override default element to take one model parameter argument.
# Use different name to fake_element_cls to avoid overwriting the dependency for
# fake_element_noparam_cls below.
@pytest.fixture
def fake_element_std_cls(fake_element_cls):
    @float_parameter("a", "Fake Parameter A")
    class FakeElement(fake_element_cls):
        def __init__(self, name, a):
            super().__init__(name)
            self.a = a

    return FakeElement


# Fake element without model parameters.
@pytest.fixture
def fake_element_noparam_cls(fake_element_cls):
    class FakeElementNoParam(fake_element_cls):
        def __init__(self, name, a):
            super().__init__(name)
            self.a = a

    return FakeElementNoParam


@pytest.fixture
def spec(
    spec,
    set_spec_constructs,
    fake_element_adapter_factory,
    fake_element_std_cls,
    fake_element_noparam_cls,
    binop_add,
    binop_sub,
    binop_mul,
    binop_div,
    binop_floordiv,
    binop_pow,
    unop_pos,
    unop_neg,
    exprfunc_abs,
    exprfunc_pos,
    exprfunc_neg,
    exprfunc_sqrt,
    exprfunc_exp,
    exprfunc_sin,
    exprfunc_cos,
    exprfunc_tan,
    exprfunc_arcsin,
    exprfunc_arccos,
    exprfunc_arctan2,
):
    spec.register_element(
        fake_element_adapter_factory(fake_element_std_cls, "fake_element")
    )
    spec.register_element(
        fake_element_adapter_factory(fake_element_noparam_cls, "fake_element_noparam")
    )
    # Have to use real Finesse operator here because the builder matches against Finesse
    # operations.
    set_spec_constructs(
        "constants",
        {"pi": 3.14159265358979323846, "c0": 299792458.0},
        "binary_operators",
        {
            "+": binop_add,
            "-": binop_sub,
            "*": binop_mul,
            "/": binop_div,
            "//": binop_floordiv,
            "**": binop_pow,
        },
        "unary_operators",
        {"+": unop_pos, "-": unop_neg},
        "expression_functions",
        {
            "abs": exprfunc_abs,
            "pos": exprfunc_pos,
            "neg": exprfunc_neg,
            "sqrt": exprfunc_sqrt,
            "exp": exprfunc_exp,
            "sin": exprfunc_sin,
            "cos": exprfunc_cos,
            "tan": exprfunc_tan,
            "arcsin": exprfunc_arcsin,
            "arccos": exprfunc_arccos,
            "arctan2": exprfunc_arctan2,
        },
    )

    return spec


@pytest.mark.parametrize("data", EXPRESSIONS + EXPRESSIONS_COMPLEX)
def test_expressions(compiler, data):
    """Expressions that evaluate to numbers."""
    model = compiler.compile(f"fake_element_noparam myel {data.script}")
    assert model.myel.a == data.pyrepr


@pytest.mark.parametrize(
    "expression,expected",
    (
        ("2*[1, 2]", 2 * np.array([1, 2])),
        ("3.141*[1, 2, 3, 4, 5]", 3.141 * np.array([1, 2, 3, 4, 5])),
        ("-10*[[1], [2], [3]]", -10 * np.array([[1], [2], [3]])),
    ),
)
def test_numerical_array(compiler, expression, expected):
    model = compiler.compile(f"fake_element_noparam myel1 {expression}")
    np.testing.assert_array_equal(model.myel1.a, expected)
