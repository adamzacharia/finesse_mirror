"""Data for use in tests."""

import math
from dataclasses import dataclass
from typing import Any
from itertools import combinations
import pytest
import numpy as np
from finesse.symbols import Constant as _CONST
from finesse.script.spec import KATSPEC as _KATSPEC


# Mappings for use in symbolic representation definitions.
_BINARY_OPERATORS = _KATSPEC.binary_operators
_UNARY_OPERATORS = _KATSPEC.unary_operators
_CONSTANTS = _KATSPEC.constants
_EXPRESSION_FUNCTIONS = _KATSPEC.expression_functions

# Some macros for internal use.
_POS = _UNARY_OPERATORS["+"]
_NEG = _UNARY_OPERATORS["-"]
_ADD = _BINARY_OPERATORS["+"]
_SUB = _BINARY_OPERATORS["-"]
_MUL = _BINARY_OPERATORS["*"]
_DIV = _BINARY_OPERATORS["/"]
_FLOORDIV = _BINARY_OPERATORS["//"]
_POW = _BINARY_OPERATORS["**"]
_ABS = _EXPRESSION_FUNCTIONS["abs"]
_COS = _EXPRESSION_FUNCTIONS["cos"]
_SIN = _EXPRESSION_FUNCTIONS["sin"]
_TAN = _EXPRESSION_FUNCTIONS["tan"]
_ACOS = _EXPRESSION_FUNCTIONS["arccos"]
_ASIN = _EXPRESSION_FUNCTIONS["arcsin"]
_ATAN2 = _EXPRESSION_FUNCTIONS["arctan2"]
_EXP = _EXPRESSION_FUNCTIONS["exp"]
_SQRT = _EXPRESSION_FUNCTIONS["sqrt"]
_PI = _CONSTANTS["pi"]


@dataclass
class _TestData:
    script: str
    generated: str
    pyrepr: Any  # Equivalent Python object.


@dataclass
class _NumericTestData(_TestData):
    symrepr: Any  # Equivalent Finesse symbolic representation.


def _test_data(*args, **kwargs):
    data = _TestData(*args, **kwargs)
    return pytest.param(data, id=data.script)


def _numeric_test_data(*args, **kwargs):
    data = _NumericTestData(*args, **kwargs)
    return pytest.param(data, id=data.script)


NONE = _test_data("none", "none", None)

BOOLEANS = (
    _test_data("false", "false", False),
    _test_data("true", "true", True),
)

STRINGS = (
    # Single quotes.
    _test_data(r"'my string'", "'my string'", "my string"),
    _test_data(r"' my string'", "' my string'", " my string"),
    _test_data(r"'  my   string  '", "'  my   string  '", "  my   string  "),
    _test_data(r"'\"my string'", "'\"my string'", '"my string'),
    _test_data(r"'\"\"my \'string'", r"""'""my \'string'""", '""my \'string'),
    # Double quotes.
    _test_data(r'"my string"', "'my string'", "my string"),
    _test_data(r'" my string"', "' my string'", " my string"),
    _test_data(r'"  my   string  "', "'  my   string  '", "  my   string  "),
    _test_data(r'"\"my string"', "'\"my string'", '"my string'),
    _test_data(r'"\"\"my \'string"', r"""'""my \'string'""", '""my \'string'),
)

CONSTANTS = (
    _numeric_test_data("pi", "pi", math.pi, _CONSTANTS["pi"]),
    _numeric_test_data("c0", "c0", 299792458.0, _CONSTANTS["c0"]),
)

# No signs allowed!
INTEGERS = (
    _numeric_test_data("0", "0", 0, _CONST("0")),
    _numeric_test_data("1", "1", 1, _CONST("1")),
    _numeric_test_data("100", "100", 100, _CONST("100")),
    _numeric_test_data("50505", "50505", 50505, _CONST("50505")),
    _numeric_test_data("1234567890", "1234567890", 1234567890, _CONST("1234567890")),
    _numeric_test_data(
        "123141242151251616110",
        "123141242151251616110",
        123141242151251616110,
        _CONST("123141242151251616110"),
    ),
    # Separation of digits with `_`.
    _numeric_test_data("1_0", "10", 10, _CONST("10")),
    _numeric_test_data("1_00", "100", 100, _CONST("100")),
    _numeric_test_data("1_000", "1000", 1000, _CONST("1000")),
    _numeric_test_data("1_000_000", "1000000", 1000000, _CONST("1000000")),
    _numeric_test_data("1_0_0_0_0_0_0", "1000000", 1000000, _CONST("1000000")),
)

UNARY_INTEGERS = (
    _numeric_test_data("+0", "0", 0, _POS(0)),
    _numeric_test_data("-0", "0", 0, _NEG(0)),
    _numeric_test_data("+15", "15", 15, _POS(15)),
    _numeric_test_data("-15", "-15", -15, _NEG(15)),
    _numeric_test_data("+50505", "50505", 50505, _POS(50505)),
    _numeric_test_data("-50505", "-50505", -50505, _NEG(50505)),
)
UNARY_FLOATS = (
    _numeric_test_data("+0.", "0.0", 0.0, _POS(0.0)),
    _numeric_test_data("-0.", "0.0", -0.0, _NEG(0.0)),
    _numeric_test_data("+0.0", "0.0", 0.0, _POS(0.0)),
    _numeric_test_data("-0.0", "0.0", 0.0, _NEG(0.0)),
    _numeric_test_data("+50505.0112", "50505.0112", 50505.0112, _POS(50505.0112)),
    _numeric_test_data("-50505.0112", "-50505.0112", -50505.0112, _NEG(50505.0112)),
    # Scientific.
    _numeric_test_data("+0.e7", "0.0", 0.0, _POS(0.0e7)),
    _numeric_test_data("+0.0e7", "0.0", 0.0, _POS(0.0e7)),
    _numeric_test_data("-0.e7", "0.0", -0.0, _NEG(0.0e7)),
    _numeric_test_data("-0.0e7", "0.0", -0.0, _NEG(0.0e7)),
    _numeric_test_data("+1.23e7", "12300000.0", 1.23e7, _POS(1.23e7)),
    _numeric_test_data("+1.23e+7", "12300000.0", 1.23e7, _POS(1.23e7)),
    _numeric_test_data("+1.23e-7", "1.23e-07", 1.23e-7, _POS(1.23e-7)),
    _numeric_test_data("-1.23e7", "-12300000.0", -1.23e7, _NEG(1.23e7)),
    _numeric_test_data("-1.23e+7", "-12300000.0", -1.23e7, _NEG(1.23e7)),
    _numeric_test_data("-1.23e-7", "-1.23e-07", -1.23e-7, _NEG(1.23e-7)),
    # Infinities.
    _numeric_test_data("+inf", "inf", float("inf"), _POS(float("inf"))),
    _numeric_test_data("-inf", "-inf", float("-inf"), _NEG(float("inf"))),
)
UNARY_IMAGINARIES = (
    _numeric_test_data("+0j", "0j", 0j, _POS(0j)),
    _numeric_test_data("+0.j", "0j", 0j, _POS(0.0j)),
    _numeric_test_data("+0.0j", "0j", 0j, _POS(0.0j)),
    _numeric_test_data("-0j", "-0j", -0j, _NEG(0j)),
    _numeric_test_data("-0.j", "-0j", -0.0j, _NEG(0.0j)),
    _numeric_test_data("-0.0j", "-0j", -0.0j, _NEG(0.0j)),
    _numeric_test_data("+1.32j", "1.32j", 1.32j, _POS(1.32j)),
    _numeric_test_data("-1.32j", "-1.32j", -1.32j, _NEG(1.32j)),
    # Scientific.
    _numeric_test_data("+0e7j", "0j", 0j, _POS(0e7j)),
    _numeric_test_data("+0.e7j", "0j", 0j, _POS(0.0e7j)),
    _numeric_test_data("+0.0e7j", "0j", 0j, _POS(0.0e7j)),
    _numeric_test_data("-0e7j", "0j", -0j, _NEG(0e7j)),
    _numeric_test_data("-0.e7j", "0j", -0j, _NEG(0.0e7j)),
    _numeric_test_data("-0.0e7j", "0j", -0j, _NEG(0.0e7j)),
    _numeric_test_data("+1.23e7j", "12300000j", 12300000j, _POS(1.23e7j)),
    _numeric_test_data("+1.23e+7j", "12300000j", 12300000j, _POS(1.23e7j)),
    _numeric_test_data("+1.23e-7j", "1.23e-07j", 1.23e-07j, _POS(1.23e-7j)),
    _numeric_test_data("-1.23e7j", "-12300000j", -12300000j, _NEG(1.23e7j)),
    _numeric_test_data("-1.23e+7j", "-12300000j", -12300000j, _NEG(1.23e7j)),
    _numeric_test_data("-1.23e-7j", "-1.23e-07j", -1.23e-07j, _NEG(1.23e-7j)),
    # Infinities.
    _numeric_test_data("+infj", "infj", complex("infj"), _POS(complex("infj"))),
    _numeric_test_data("-infj", "-infj", complex("-infj"), _NEG(complex("infj"))),
)

# No signs allowed!
FLOATS_STD = (
    _numeric_test_data("0.", "0.0", 0.0, _CONST(0.0)),
    _numeric_test_data("0.0", "0.0", 0.0, _CONST(0.0)),
    _numeric_test_data("0.00000", "0.0", 0.0, _CONST(0.00000)),
    _numeric_test_data(
        "0.00000000000001", "1e-14", 0.00000000000001, _CONST(0.00000000000001)
    ),
    _numeric_test_data("1.", "1.0", 1.0, _CONST(1.0)),
    _numeric_test_data("1.0", "1.0", 1.0, _CONST(1.0)),
    _numeric_test_data("1.10", "1.1", 1.1, _CONST(1.10)),
    _numeric_test_data("1.10000", "1.1", 1.1, _CONST(1.10000)),
    _numeric_test_data("15.151", "15.151", 15.151, _CONST(15.151)),
    # Separation of digits with `_`.
    _numeric_test_data("1_0.", "10.0", 10.0, _CONST(10.0)),
    _numeric_test_data("1_00.", "100.0", 100.0, _CONST(100.0)),
    _numeric_test_data("1_000.", "1000.0", 1000.0, _CONST(1000.0)),
    _numeric_test_data("1_000_000.", "1000000.0", 1000000.0, _CONST(1000000.0)),
    _numeric_test_data("1_0_0_0_0_0_0.", "1000000.0", 1000000.0, _CONST(1000000.0)),
)
FLOATS_SCIENTIFIC = (
    _numeric_test_data("0.e7", "0.0", 0e7, _CONST(0.0)),
    _numeric_test_data("0.0e7", "0.0", 0e7, _CONST(0.0)),
    _numeric_test_data("1.23e7", "12300000.0", 1.23e7, _CONST(1.23e7)),
    _numeric_test_data("1.23e+7", "12300000.0", 1.23e7, _CONST(1.23e7)),
    _numeric_test_data("1.23e-7", "1.23e-07", 1.23e-7, _CONST(1.23e-7)),
    # Separation of digits with `_`.
    _numeric_test_data("1_0e3", "10000.0", 10000.0, _CONST(10000.0)),
    _numeric_test_data("1_00e3", "10000.0", 10000.0, _CONST(10000.0)),
    _numeric_test_data("1_000e3", "1000000.0", 1000000.0, _CONST(1000000.0)),
    _numeric_test_data("1_000_000e-3", "1000.0", 1000.0, _CONST(1000.0)),
    _numeric_test_data("1_0_0_0_0_0_0e-3", "1000.0", 1000.0, _CONST(1000.0)),
    _numeric_test_data("1_0.e3", "10000.0", 10000.0, _CONST(10000.0)),
    _numeric_test_data("1_00.e3", "10000.0", 10000.0, _CONST(10000.0)),
    _numeric_test_data("1_000.e3", "1000000.0", 1000000.0, _CONST(1000000.0)),
    _numeric_test_data("1_000_000.e-3", "1000.0", 1000.0, _CONST(1000.0)),
    _numeric_test_data("1_0_0_0_0_0_0.e-3", "1000.0", 1000.0, _CONST(1000.0)),
    _numeric_test_data("1_0.0e3", "10000.0", 10000.0, _CONST(10000.0)),
    _numeric_test_data("1_00.0e3", "10000.0", 10000.0, _CONST(10000.0)),
    _numeric_test_data("1_000.0e3", "1000000.0", 1000000.0, _CONST(1000000.0)),
    _numeric_test_data("1_000_000.0e-3", "1000.0", 1000.0, _CONST(1000.0)),
    _numeric_test_data("1_0_0_0_0_0_0.0e-3", "1000.0", 1000.0, _CONST(1000.0)),
    _numeric_test_data("1_0.1_2e3", "10000.12", 10000.12, _CONST(10000.12)),
    _numeric_test_data("1_00.1_2e3", "10000.12", 10000.12, _CONST(10000.12)),
    _numeric_test_data("1_000.1_2e3", "1000000.12", 1000000.12, _CONST(1000000.12)),
    _numeric_test_data("1_000_000.1_2e-3", "1000.12", 1000.12, _CONST(1000.12)),
    _numeric_test_data("1_0_0_0_0_0_0.1_2e-3", "1000.12", 1000.12, _CONST(1000.12)),
)
FLOATS_INF = (_numeric_test_data("inf", "inf", float("inf"), _CONST(float("inf"))),)
FLOATS = (*FLOATS_STD, *FLOATS_SCIENTIFIC, *FLOATS_INF)

# No signs allowed!
# NOTE: the generator forms may seem counter-intuitive in places but match that of
# Python's repr() for complex numbers.
IMAGINARIES = (
    _numeric_test_data("0j", "0j", 0j, _CONST(0j)),
    _numeric_test_data("0.j", "0j", 0.0j, _CONST(0.0j)),
    _numeric_test_data("0.0j", "0j", 0.0j, _CONST(0.0j)),
    _numeric_test_data("10j", "10j", 10j, _CONST(10j)),
    _numeric_test_data("1.32j", "1.32j", 1.32j, _CONST(1.32j)),
    # Scientific.
    _numeric_test_data("0e7j", "0j", 0e7j, _CONST(0j)),
    _numeric_test_data("0.e7j", "0j", 0.0e7j, _CONST(0.0j)),
    _numeric_test_data("0.0e7j", "0j", 0.0e7j, _CONST(0.0j)),
    _numeric_test_data("1.23e7j", "12300000j", 1.23e7j, _CONST(1.23e7j)),
    _numeric_test_data("1.23e+7j", "12300000j", 1.23e7j, _CONST(1.23e7j)),
    _numeric_test_data("1.23e-7j", "1.23e-07j", 1.23e-7j, _CONST(1.23e-7j)),
    # Infinities.
    _numeric_test_data("infj", "infj", complex("infj"), _CONST(complex("infj"))),
    # Separation of digits with `_`.
    _numeric_test_data("1_0j", "10j", 10j, _CONST(10j)),
)

ARRAYS_STD = (
    _test_data("[]", "[]", []),
    _test_data("[[]]", "[[]]", [[]]),
    _test_data("[[[]]]", "[[[]]]", [[[]]]),
    _test_data("[1]", "[1]", [1]),
    _test_data("[[1]]", "[[1]]", [[1]]),
    _test_data("[[[1]]]", "[[[1]]]", [[[1]]]),
    _test_data("[1, 2]", "[1, 2]", [1, 2]),
    _test_data("[[1], 2]", "[[1], 2]", [[1], 2]),
    _test_data("[[[1], 2], 3]", "[[[1], 2], 3]", [[[1], 2], 3]),
    _test_data(
        "[1, 2, [3, 4], [5, 6, [7, 8, [9, 10, [11]]]]]",
        "[1, 2, [3, 4], [5, 6, [7, 8, [9, 10, [11]]]]]",
        [1, 2, [3, 4], [5, 6, [7, 8, [9, 10, [11]]]]],
    ),
    _test_data("[[[1, 2]], [[3, 4]]]", "[[[1, 2]], [[3, 4]]]", [[[1, 2]], [[3, 4]]]),
)
ARRAYS_WHITESPACE = (
    _test_data("[ ]", "[]", []),
    _test_data("[[ ]]", "[[]]", [[]]),
    _test_data("[ [ [ ]]]", "[[[]]]", [[[]]]),
    _test_data("[[ []] ]", "[[[]]]", [[[]]]),
    _test_data("[ 1 ]", "[1]", [1]),
    _test_data("[[1 ]]", "[[1]]", [[1]]),
    _test_data("[[ [1 ]] ]", "[[[1]]]", [[[1]]]),
    _test_data("[1,   2 ]", "[1, 2]", [1, 2]),
    _test_data("[[1 ]  ,   2  ]", "[[1], 2]", [[1], 2]),
    _test_data("[ [ [1], 2  ] ,   3 ]", "[[[1], 2], 3]", [[[1], 2], 3]),
    _test_data(
        "[ [[1   , 2  ] ], [[ 3 , 4 ] ]   ]",
        "[[[1, 2]], [[3, 4]]]",
        [[[1, 2]], [[3, 4]]],
    ),
)
ARRAYS = (*ARRAYS_STD, *ARRAYS_WHITESPACE)

NUMBER_EXPRESSIONS = (
    _numeric_test_data("2+3", "2+3", 2 + 3, _ADD(2, 3)),
    _numeric_test_data("2-3", "2-3", 2 - 3, _SUB(2, 3)),
    _numeric_test_data("2*3", "2*3", 2 * 3, _MUL(2, 3)),
    _numeric_test_data("2/3", "2/3", 2 / 3, _DIV(2, 3)),
    _numeric_test_data("2//3", "2//3", 2 // 3, _FLOORDIV(2, 3)),
    _numeric_test_data("2**3", "2**3", 2**3, _POW(2, 3)),
    _numeric_test_data("2+3*4", "2+3*4", 2 + 3 * 4, _ADD(2, _MUL(3, 4))),
    _numeric_test_data("3*4+2", "3*4+2", 3 * 4 + 2, _ADD(_MUL(3, 4), 2)),
    _numeric_test_data("3+5**2", "3+5**2", 3 + 5**2, _ADD(3, _POW(5, 2))),
    _numeric_test_data("3*5**2", "3*5**2", 3 * 5**2, _MUL(3, _POW(5, 2))),
    _numeric_test_data("sqrt(1+3)+5", "sqrt(1+3)+5", 7.0, _SQRT(1 + 3) + 5),
    _numeric_test_data("4**3**2", "4**3**2", 4**3**2, _POW(4, _POW(3, 2))),
    _numeric_test_data("10/5/2", "10/5/2", 10 / 5 / 2, _DIV(_DIV(10, 5), 2)),
    # Nested unaries.
    _numeric_test_data("--1", "1", 1, _NEG(_NEG(1))),
    _numeric_test_data("-+1", "-1", -1, _NEG(_POS(1))),
    _numeric_test_data("++1", "1", 1, _POS(_POS(1))),
    _numeric_test_data("+-1", "-1", -1, _POS(_NEG(1))),
    _numeric_test_data("---1", "-1", -1, _NEG(_NEG(_NEG(1)))),
    _numeric_test_data("-+-1", "1", 1, _NEG(_POS(_NEG(1)))),
    _numeric_test_data("-+-+1", "1", 1, _NEG(_POS(_NEG(_POS(1))))),
    _numeric_test_data(
        "-+-+---1", "-1", -1, _NEG(_POS(_NEG(_POS(_NEG(_NEG(_NEG(1)))))))
    ),
)

COMPLEX_NUMBER_EXPRESSIONS = (
    _numeric_test_data("+0+0j", "+0+0j", +0 + 0j, _ADD(_POS(0), 0j)),
    _numeric_test_data("+0-0j", "+0-0j", +0 - 0j, _SUB(_POS(0), 0j)),
    _numeric_test_data("+0+1.23j", "+0+1.23j", +0 + 1.23j, _ADD(_POS(0), 1.23j)),
    _numeric_test_data("+0-1.23j", "+0-1.23j", +0 - 1.23j, _SUB(_POS(0), 1.23j)),
    _numeric_test_data("+0.+0j", "+0.+0j", +0.0 + 0j, _ADD(_POS(0.0), 0j)),
    _numeric_test_data("+0.-0j", "+0.-0j", +0.0 - 0j, _SUB(_POS(0.0), 0j)),
    _numeric_test_data("+0.+1.23j", "+0.+1.23j", +0.0 + 1.23j, _ADD(_POS(0.0), 1.23j)),
    _numeric_test_data("+0.-1.23j", "+0.-1.23j", +0.0 - 1.23j, _SUB(_POS(0.0), 1.23j)),
    _numeric_test_data("+0.0+0j", "+0.0+0j", +0.0 + 0j, _ADD(_POS(0.0), 0j)),
    _numeric_test_data("+0.0-0j", "+0.0-0j", +0.0 - 0j, _SUB(_POS(0.0), 0j)),
    _numeric_test_data(
        "+0.0+1.23j", "+0.0+1.23j", +0.0 + 1.23j, _ADD(_POS(0.0), 1.23j)
    ),
    _numeric_test_data(
        "+0.0-1.23j", "+0.0-1.23j", +0.0 - 1.23j, _SUB(_POS(0.0), 1.23j)
    ),
    _numeric_test_data("-0+0j", "-0+0j", -0 + 0j, _ADD(_NEG(0), 0j)),
    _numeric_test_data("-0-0j", "-0-0j", -0 - 0j, _SUB(_NEG(0), 0j)),
    _numeric_test_data("-0+1.23j", "-0+1.23j", -0 + 1.23j, _ADD(_NEG(0), 1.23j)),
    _numeric_test_data("-0-1.23j", "-0-1.23j", -0 - 1.23j, _SUB(_NEG(0), 1.23j)),
    _numeric_test_data("-0.+0j", "-0.+0j", -0.0 + 0j, _ADD(_NEG(0.0), 0j)),
    _numeric_test_data("-0.-0j", "-0.-0j", -0.0 - 0j, _SUB(_NEG(0.0), 0j)),
    _numeric_test_data("-0.+1.23j", "-0.+1.23j", -0.0 + 1.23j, _ADD(_NEG(0.0), 1.23j)),
    _numeric_test_data("-0.-1.23j", "-0.-1.23j", -0.0 - 1.23j, _SUB(_NEG(0.0), 1.23j)),
    _numeric_test_data("-0.0+0j", "-0.0+0j", -0.0 + 0j, _ADD(_NEG(0.0), 0j)),
    _numeric_test_data("-0.0-0j", "-0.0-0j", -0.0 - 0j, _SUB(_NEG(0.0), 0j)),
    _numeric_test_data(
        "-0.0+1.23j", "-0.0+1.23j", -0.0 + 1.23j, _ADD(_NEG(0.0), 1.23j)
    ),
    _numeric_test_data(
        "-0.0-1.23j", "-0.0-1.23j", -0.0 - 1.23j, _SUB(_NEG(0.0), 1.23j)
    ),
    _numeric_test_data("+1.23+10j", "+1.23+10j", +1.23 + 10j, _ADD(_POS(1.23), 10j)),
    _numeric_test_data("+1.23-10j", "+1.23-10j", +1.23 - 10j, _SUB(_POS(1.23), 10j)),
    _numeric_test_data(
        "+1.23+1.23j", "+1.23+1.23j", +1.23 + 1.23j, _ADD(_POS(1.23), 1.23j)
    ),
    _numeric_test_data(
        "+1.23-1.23j", "+1.23-1.23j", +1.23 - 1.23j, _SUB(_POS(1.23), 1.23j)
    ),
    _numeric_test_data("-1.23+10j", "-1.23+10j", -1.23 + 10j, _ADD(_NEG(1.23), 10j)),
    _numeric_test_data("-1.23-10j", "-1.23-10j", -1.23 - 10j, _SUB(_NEG(1.23), 10j)),
    _numeric_test_data(
        "-1.23+1.23j", "-1.23+1.23j", -1.23 + 1.23j, _ADD(_NEG(1.23), 1.23j)
    ),
    _numeric_test_data(
        "-1.23-1.23j", "-1.23-1.23j", -1.23 - 1.23j, _SUB(_NEG(1.23), 1.23j)
    ),
    # Scientific.
    _numeric_test_data(
        "+1.23e7+10j", "+1.23e7+10j", +1.23e7 + 10j, _ADD(_POS(1.23e7), 10j)
    ),
    _numeric_test_data(
        "+1.23e+7+10j", "+1.23e+7+10j", +1.23e7 + 10j, _ADD(_POS(1.23e7), 10j)
    ),
    _numeric_test_data(
        "+1.23e-7+10j", "+1.23e-7+10j", +1.23e-7 + 10j, _ADD(_POS(1.23e-7), 10j)
    ),
    _numeric_test_data(
        "+1.23e7-10j", "+1.23e7-10j", +1.23e7 - 10j, _SUB(_POS(1.23e7), 10j)
    ),
    _numeric_test_data(
        "+1.23e+7-10j", "+1.23e+7-10j", +1.23e7 - 10j, _SUB(_POS(1.23e7), 10j)
    ),
    _numeric_test_data(
        "+1.23e-7-10j", "+1.23e-7-10j", +1.23e-7 - 10j, _SUB(_POS(1.23e-7), 10j)
    ),
    _numeric_test_data(
        "+1.23e7+1.23j", "+1.23e7+1.23j", +1.23e7 + 1.23j, _ADD(_POS(1.23e7), 1.23j)
    ),
    _numeric_test_data(
        "+1.23e+7+1.23j", "+1.23e+7+1.23j", +1.23e7 + 1.23j, _ADD(_POS(1.23e7), 1.23j)
    ),
    _numeric_test_data(
        "+1.23e-7+1.23j", "+1.23e-7+1.23j", +1.23e-7 + 1.23j, _ADD(_POS(1.23e-7), 1.23j)
    ),
    _numeric_test_data(
        "+1.23e7-1.23j", "+1.23e7-1.23j", +1.23e7 - 1.23j, _SUB(_POS(1.23e7), 1.23j)
    ),
    _numeric_test_data(
        "+1.23e+7-1.23j", "+1.23e+7-1.23j", +1.23e7 - 1.23j, _SUB(_POS(1.23e7), 1.23j)
    ),
    _numeric_test_data(
        "+1.23e-7-1.23j", "+1.23e-7-1.23j", +1.23e-7 - 1.23j, _SUB(_POS(1.23e-7), 1.23j)
    ),
    _numeric_test_data(
        "-1.23e7+10j", "-1.23e7+10j", -1.23e7 + 10j, _ADD(_NEG(1.23e7), 10j)
    ),
    _numeric_test_data(
        "-1.23e+7+10j", "-1.23e+7+10j", -1.23e7 + 10j, _ADD(_NEG(1.23e7), 10j)
    ),
    _numeric_test_data(
        "-1.23e-7+10j", "-1.23e-7+10j", -1.23e-7 + 10j, _ADD(_NEG(1.23e-7), 10j)
    ),
    _numeric_test_data(
        "-1.23e7-10j", "-1.23e7-10j", -1.23e7 - 10j, _SUB(_NEG(1.23e7), 10j)
    ),
    _numeric_test_data(
        "-1.23e+7-10j", "-1.23e+7-10j", -1.23e7 - 10j, _SUB(_NEG(1.23e7), 10j)
    ),
    _numeric_test_data(
        "-1.23e-7-10j", "-1.23e-7-10j", -1.23e-7 - 10j, _SUB(_NEG(1.23e-7), 10j)
    ),
    _numeric_test_data(
        "-1.23e7+1.23j", "-1.23e7+1.23j", -1.23e7 + 1.23j, _ADD(_NEG(1.23e7), 1.23j)
    ),
    _numeric_test_data(
        "-1.23e+7+1.23j", "-1.23e+7+1.23j", -1.23e7 + 1.23j, _ADD(_NEG(1.23e7), 1.23j)
    ),
    _numeric_test_data(
        "-1.23e-7+1.23j", "-1.23e-7+1.23j", -1.23e-7 + 1.23j, _ADD(_NEG(1.23e-7), 1.23j)
    ),
    _numeric_test_data(
        "-1.23e7-1.23j", "-1.23e7-1.23j", -1.23e7 - 1.23j, _SUB(_NEG(1.23e7), 1.23j)
    ),
    _numeric_test_data(
        "-1.23e+7-1.23j", "-1.23e+7-1.23j", -1.23e7 - 1.23j, _SUB(_NEG(1.23e7), 1.23j)
    ),
    _numeric_test_data(
        "-1.23e-7-1.23j", "-1.23e-7-1.23j", -1.23e-7 - 1.23j, _SUB(_NEG(1.23e-7), 1.23j)
    ),
    # Infinities.
    _numeric_test_data(
        "+1.23+infj",
        "+1.23+infj",
        +1.23 + complex("infj"),
        _ADD(_POS(1.23), complex("infj")),
    ),
    _numeric_test_data(
        "+1.23-infj",
        "+1.23-infj",
        +1.23 - complex("infj"),
        _SUB(_POS(1.23), complex("infj")),
    ),
    _numeric_test_data(
        "-1.23+infj",
        "-1.23+infj",
        -1.23 + complex("infj"),
        _ADD(_NEG(1.23), complex("infj")),
    ),
    _numeric_test_data(
        "-1.23-infj",
        "-1.23-infj",
        -1.23 - complex("infj"),
        _SUB(_NEG(1.23), complex("infj")),
    ),
    _numeric_test_data(
        "+inf+infj",
        "+inf+infj",
        float("+inf") + complex("infj"),
        _ADD(_POS(float("inf")), complex("infj")),
    ),
    _numeric_test_data(
        "+inf-infj",
        "+inf-infj",
        float("+inf") - complex("infj"),
        _SUB(_POS(float("inf")), complex("infj")),
    ),
    _numeric_test_data(
        "-inf+infj",
        "-inf+infj",
        float("-inf") + complex("infj"),
        _ADD(_NEG(float("inf")), complex("infj")),
    ),
    _numeric_test_data(
        "-inf-infj",
        "-inf-infj",
        float("-inf") - complex("infj"),
        _SUB(_NEG(float("inf")), complex("infj")),
    ),
    # Infinities with scientific.
    _numeric_test_data(
        "+1.23e7+infj",
        "+1.23e7+infj",
        +1.23e7 + complex("infj"),
        _ADD(_POS(1.23e7), complex("infj")),
    ),
    _numeric_test_data(
        "+1.23e7-infj",
        "+1.23e7-infj",
        +1.23e7 - complex("infj"),
        _SUB(_POS(1.23e7), complex("infj")),
    ),
    _numeric_test_data(
        "+1.23e+7+infj",
        "+1.23e+7+infj",
        +1.23e7 + complex("infj"),
        _ADD(_POS(1.23e7), complex("infj")),
    ),
    _numeric_test_data(
        "+1.23e+7-infj",
        "+1.23e+7-infj",
        +1.23e7 - complex("infj"),
        _SUB(_POS(1.23e7), complex("infj")),
    ),
    _numeric_test_data(
        "+1.23e-7+infj",
        "+1.23e-7+infj",
        +1.23e-7 + complex("infj"),
        _ADD(_POS(1.23e-7), complex("infj")),
    ),
    _numeric_test_data(
        "+1.23e-7-infj",
        "+1.23e-7-infj",
        +1.23e-7 - complex("infj"),
        _SUB(_POS(1.23e-7), complex("infj")),
    ),
    _numeric_test_data(
        "-1.23e7+infj",
        "-1.23e7+infj",
        -1.23e7 + complex("infj"),
        _ADD(_NEG(1.23e7), complex("infj")),
    ),
    _numeric_test_data(
        "-1.23e7-infj",
        "-1.23e7-infj",
        -1.23e7 - complex("infj"),
        _SUB(_NEG(1.23e7), complex("infj")),
    ),
    _numeric_test_data(
        "-1.23e+7+infj",
        "-1.23e+7+infj",
        -1.23e7 + complex("infj"),
        _ADD(_NEG(1.23e7), complex("infj")),
    ),
    _numeric_test_data(
        "-1.23e+7-infj",
        "-1.23e+7-infj",
        -1.23e7 - complex("infj"),
        _SUB(_NEG(1.23e7), complex("infj")),
    ),
    _numeric_test_data(
        "-1.23e-7+infj",
        "-1.23e-7+infj",
        -1.23e-7 + complex("infj"),
        _ADD(_NEG(1.23e-7), complex("infj")),
    ),
    _numeric_test_data(
        "-1.23e-7-infj",
        "-1.23e-7-infj",
        -1.23e-7 - complex("infj"),
        _SUB(_NEG(1.23e-7), complex("infj")),
    ),
    _numeric_test_data(
        "+inf+1.23e7j",
        "+inf+1.23e7j",
        float("+inf") + 1.23e7j,
        _ADD(_POS(float("inf")), complex("1.23e7j")),
    ),
    _numeric_test_data(
        "+inf-1.23e7j",
        "+inf-1.23e7j",
        float("+inf") - 1.23e7j,
        _SUB(_POS(float("inf")), complex("1.23e7j")),
    ),
    _numeric_test_data(
        "+inf+1.23e+7j",
        "+inf+1.23e+7j",
        float("+inf") + 1.23e7j,
        _ADD(_POS(float("inf")), complex("1.23e+7j")),
    ),
    _numeric_test_data(
        "+inf-1.23e+7j",
        "+inf-1.23e+7j",
        float("+inf") - 1.23e7j,
        _SUB(_POS(float("inf")), complex("1.23e+7j")),
    ),
    _numeric_test_data(
        "+inf+1.23e-7j",
        "+inf+1.23e-7j",
        float("+inf") + 1.23e-7j,
        _ADD(_POS(float("inf")), complex("1.23e-7j")),
    ),
    _numeric_test_data(
        "+inf-1.23e-7j",
        "+inf-1.23e-7j",
        float("+inf") - 1.23e-7j,
        _SUB(_POS(float("inf")), complex("1.23e-7j")),
    ),
    _numeric_test_data(
        "-inf+1.23e7j",
        "-inf+1.23e7j",
        float("-inf") + 1.23e7j,
        _ADD(_NEG(float("inf")), complex("1.23e7j")),
    ),
    _numeric_test_data(
        "-inf-1.23e7j",
        "-inf-1.23e7j",
        float("-inf") - 1.23e7j,
        _SUB(_NEG(float("inf")), complex("1.23e7j")),
    ),
    _numeric_test_data(
        "-inf+1.23e+7j",
        "-inf+1.23e+7j",
        float("-inf") + 1.23e7j,
        _ADD(_NEG(float("inf")), complex("1.23e+7j")),
    ),
    _numeric_test_data(
        "-inf-1.23e+7j",
        "-inf-1.23e+7j",
        float("-inf") - 1.23e7j,
        _SUB(_NEG(float("inf")), complex("1.23e+7j")),
    ),
    _numeric_test_data(
        "-inf+1.23e-7j",
        "-inf+1.23e-7j",
        float("-inf") + 1.23e-7j,
        _ADD(_NEG(float("inf")), complex("1.23e-7j")),
    ),
    _numeric_test_data(
        "-inf-1.23e-7j",
        "-inf-1.23e-7j",
        float("-inf") - 1.23e-7j,
        _SUB(_NEG(float("inf")), complex("1.23e-7j")),
    ),
)

FUNCTION_EXPRESSIONS = (
    # Single argument.
    _numeric_test_data("cos(0)", "cos(0)", 1.0, _COS(0)),
    _numeric_test_data("cos(3.141)", "cos(3.141)", math.cos(3.141), _COS(3.141)),
    _numeric_test_data(
        "cos(1.8446744073709552923592595329252523523e+19)",
        "cos(1.8446744073709552923592595329252523523e+19)",
        math.cos(1.8446744073709552923592595329252523523e19),
        _COS(1.8446744073709552923592595329252523523e19),
    ),
    _numeric_test_data("cos(pi)", "cos(pi)", -1.0, _COS(_PI)),
    _numeric_test_data("cos(pi/2)", "cos(pi/2)", math.cos(math.pi / 2), _COS(_PI / 2)),
    _numeric_test_data(
        "cos(3*pi/2)", "cos(3*pi/2)", math.cos(3 * math.pi / 2), _COS(3 * _PI / 2)
    ),
    _numeric_test_data(
        "exp(1j*pi)", "exp(1j*pi)", -1 + 1.2246467991473532e-16j, _EXP(1j * _PI)
    ),
    # Multiple arguments.
    _numeric_test_data(
        "arctan2(0, 0)", "arctan2(0, 0)", math.atan2(0, 0), _ATAN2(0, 0)
    ),
    _numeric_test_data(
        "arctan2(1, 1)", "arctan2(1, 1)", math.atan2(1, 1), _ATAN2(1, 1)
    ),
    _numeric_test_data(
        "arctan2(1.23e-5, 6.43e-7)",
        "arctan2(1.23e-5, 6.43e-7)",
        math.atan2(1.23e-5, 6.43e-7),
        _ATAN2(1.23e-5, 6.43e-7),
    ),
    _numeric_test_data(
        "arctan2(pi, pi)", "arctan2(pi, pi)", math.pi / 4, _ATAN2(_PI, _PI)
    ),
    # Nested functions.
    _numeric_test_data(
        "(1-cos(2*8.8))/2",
        "(1-cos(2*8.8))/2",
        ((1 - math.cos(17.6)) / 2),
        ((1 - _COS(2 * 8.8)) / 2),
    ),
    _numeric_test_data("arccos(cos(pi))", "arccos(cos(pi))", math.pi, _ACOS(_COS(_PI))),
    _numeric_test_data(
        "arcsin(sin(pi/2))", "arcsin(sin(pi/2))", math.pi / 2, _ASIN(_SIN(_PI / 2))
    ),
    # Compound expressions.
    _numeric_test_data(
        "3.141*sin(3.141)",
        "3.141*sin(3.141)",
        3.141 * math.sin(3.141),
        3.141 * _SIN(3.141),
    ),
    _numeric_test_data(
        "-3.141*tan(3.141)",
        "-3.141*tan(3.141)",
        -3.141 * math.tan(3.141),
        -3.141 * _TAN(3.141),
    ),
    _numeric_test_data(
        "-10*abs(1.82)*pos(3.141)",
        "-10*abs(1.82)*pos(3.141)",
        -18.2 * 3.141,
        -10 * _ABS(1.82) * 3.141,
    ),
)

PARENTHESISED_EXPRESSIONS = (
    _numeric_test_data("(3*5)**2", "(3*5)**2", 225, _POW(_MUL(3, 5), 2)),
    _numeric_test_data("(2+3)*4", "(2+3)*4", 20, _MUL(_ADD(2, 3), 4)),
    _numeric_test_data("(4**3)**2", "(4**3)**2", 4096, _POW(_POW(4, 3), 2)),
    _numeric_test_data("10/(5/2)", "10/(5/2)", 4.0, _DIV(10, _DIV(5, 2))),
    _numeric_test_data(
        "(cos(pi)+(10//4)-3)*5",
        "(cos(pi)-1)*5",
        -10.0,
        _MUL(_SUB(_ADD(_COS(_PI), _FLOORDIV(10, 4)), 3), 5),
    ),
    # With whitespace.
    _numeric_test_data("(1 + 1)", "(1+1)", 2, _ADD(1, 1)),
    _numeric_test_data("((1 + 1))", "(1+1)", 2, _ADD(1, 1)),
    _numeric_test_data("(((1 + 1)))", "(1+1)", 2, _ADD(1, 1)),
    _numeric_test_data("(1+ 1)", "(1+1)", 2, _ADD(1, 1)),
    _numeric_test_data("(1 +1)", "(1+1)", 2, _ADD(1, 1)),
    _numeric_test_data("( 1 + 1)", "(1+1)", 2, _ADD(1, 1)),
    _numeric_test_data("(1 + 1 )", "(1+1)", 2, _ADD(1, 1)),
    _numeric_test_data("( 1 + 1 )", "(1+1)", 2, _ADD(1, 1)),
    _numeric_test_data("(1   +  1 )", "(1+1)", 2, _ADD(1, 1)),
    _numeric_test_data("( 1   +  1)", "(1+1)", 2, _ADD(1, 1)),
    _numeric_test_data(
        "(  (1 + (2 - 3) ) * 5)", "((1+(2-3))*5)", 0.0, _MUL(_ADD(1, _SUB(2, 3)), 5)
    ),
    _numeric_test_data(
        "((( cos(  pi ) + (10//4) - 3) ) * 5)",
        "(((cos(pi)+(10//4)-3))*5)",
        -10.0,
        _MUL(_SUB(_ADD(_COS(_PI), _FLOORDIV(10, 4)), 3), 5),
    ),
)

# All expressions.
# Note: we separate out complex/imaginary numbers here; they're not allowed as model
# element values so we apply a separate test.
EXPRESSIONS = (
    CONSTANTS
    + UNARY_INTEGERS
    + UNARY_FLOATS
    + NUMBER_EXPRESSIONS
    + FUNCTION_EXPRESSIONS
    + PARENTHESISED_EXPRESSIONS
)
EXPRESSIONS_COMPLEX = UNARY_IMAGINARIES + COMPLEX_NUMBER_EXPRESSIONS

SI_PREFICES = {
    # Taken from lexer NUMBER tokeniser.
    "p": -12,
    "n": -9,
    "u": -6,
    "m": -3,
    "k": 3,
    "M": 6,
    "G": 9,
    "T": 12,
}

# Reflectivity, transmissivity and loss sets (all add up to 1).
RTL_SETS = (
    (1, 0, 0),
    (0, 1, 0),
    (0, 0, 1),
    (0.5, 0.5, 0),
    (0.5, 0, 0.5),
    (0, 0.5, 0.5),
    (0.1, 0.1, 0.8),
    (0.9, 0.09, 0.01),
)

# Laser powers.
LASER_POWERS = tuple(np.linspace(0, 1000, 10))

RADII_OF_CURVATURES = (
    np.inf,
    -np.inf,
    1,
    -1,
    3.141,
    -3.141,
    6.282,
    -6.282,
    1e9,
    -1e9,
)

# Rcx and Rcy pairs.
RADII_OF_CURVATURE_PAIRS = tuple(combinations(RADII_OF_CURVATURES, 2))
