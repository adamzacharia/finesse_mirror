"""Kat file parser expression parsing fuzzing tests."""

import pytest
from hypothesis import given, note, assume
from hypothesis.strategies import floats
from .....util import recursive_expressions

# Floats that can be parsed as expressions. Numpy limits the available precision when multiplying
# numbers that evaluate to integers so we artificially limit it here too as we are not testing
# precision here.
FLOATS_NOINF = floats(
    min_value=-1, max_value=1, width=16, allow_nan=False, allow_infinity=False
)


@pytest.mark.xfail(reason="Some hypothesis bug? Will be revisited with the new parser.")
@given(value=recursive_expressions())
def test_expression_fuzzing(syntax_parser, value):
    """Test that expressions parse properly."""
    note(f"Expression: {value}")

    try:
        value = eval(value)
    except (OverflowError, ZeroDivisionError):
        # Not much we can do.
        assume(False)

    result = syntax_parser.parse(f"fakefield {value}")
    rval = result["fakefield"].args[0]

    try:
        rval = rval.eval()
    except AttributeError:
        pass

    assert rval == value


@given(a=FLOATS_NOINF)
def test_expression_identity(syntax_parser, a):
    result = syntax_parser.parse(f"fakefield 1*{a}")
    assert result["fakefield"].args[0].eval() == a


@given(a=FLOATS_NOINF)
def test_expression_zero(syntax_parser, a):
    result = syntax_parser.parse(f"fakefield 0*{a}")
    assert result["fakefield"].args[0].eval() == 0


@given(a=FLOATS_NOINF, b=FLOATS_NOINF)
def test_expression_commutativity(syntax_parser, a, b):
    result1 = syntax_parser.parse(f"fakefield {a}*{b}")
    result2 = syntax_parser.parse(f"fakefield {b}*{a}")
    assert result1["fakefield"].args[0].eval() == result2["fakefield"].args[0].eval()


@given(a=FLOATS_NOINF, b=FLOATS_NOINF, c=FLOATS_NOINF)
def test_expression_associativity(syntax_parser, a, b, c):
    result1 = syntax_parser.parse(f"fakefield ({a}*{b})*{c}")
    result2 = syntax_parser.parse(f"fakefield {a}*({b}*{c})")
    assert result1["fakefield"].args[0].eval() == result2["fakefield"].args[0].eval()


@given(a=FLOATS_NOINF, b=FLOATS_NOINF, c=FLOATS_NOINF)
def test_expression_distributivity(syntax_parser, a, b, c):
    result1 = syntax_parser.parse(f"fakefield {a}*({b}+{c})")
    result2 = syntax_parser.parse(f"fakefield ({a}*{b})+({a}*{c})")
    assert result1["fakefield"].args[0].eval() == result2["fakefield"].args[0].eval()
