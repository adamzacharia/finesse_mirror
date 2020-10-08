"""Kat file parser number syntax tests.

Note that complex numbers and numbers with unary operators ("+" and "-") are tested in
test_expressions.py.
"""

import pytest
from finesse.script import KatParserError
from ...data import SI_PREFICES, INTEGERS, FLOATS, IMAGINARIES


@pytest.mark.parametrize("number,expected", INTEGERS + FLOATS + IMAGINARIES)
def test_numbers(syntax_parser, number, expected):
    result = syntax_parser.parse(f"model fakefield {number}")
    assert result["fakefield"].args[0] == expected


def test_numbers_with_float_exponents_are_invalid(syntax_parser):
    """Test that numbers with float exponents are invalid.

    Only integer exponents are allowed by Python's :func:`float`.
    """
    with pytest.raises(KatParserError):
        syntax_parser.parse(f"model fakefield 3.141e2.2")


@pytest.mark.parametrize("prefix,exponent", SI_PREFICES.items())
def test_numbers_with_si_prefices(syntax_parser, prefix, exponent):
    result = syntax_parser.parse(f"model fakefield 3.141{prefix}")
    assert result["fakefield"].args[0] == float(f"3.141e{exponent}")


@pytest.mark.parametrize("prefix", SI_PREFICES)
def test_numbers_with_si_prefices_and_scientific_notation_invalid(
    syntax_parser, prefix
):
    """Test that numbers with SI prefices and scientific notation together are invalid."""
    with pytest.raises(KatParserError, match=r"unexpected token 'e'"):
        syntax_parser.parse(f"model fakefield 3.141{prefix}e-6")

    with pytest.raises(KatParserError, match=rf"unexpected token '{prefix}'"):
        syntax_parser.parse(f"model fakefield 3.141e-6{prefix}")


@pytest.mark.parametrize("fakeprefix", ("mm", "nn", "pp", "z", "o", "l", "r", "i"))
def test_numbers_with_invalid_si_prefices_invalid(syntax_parser, fakeprefix):
    """Test that numbers with invalid SI prefices cause an error."""
    # Note: we can't search the error message for exact token because e.g. 'pp' will match 'p'.
    with pytest.raises(KatParserError, match=r"unexpected token"):
        syntax_parser.parse(f"model fakefield 3.141{fakeprefix}")


@pytest.mark.parametrize("prefix", SI_PREFICES)
def test_numbers_with_scientific_exponents_and_si_prefices_invalid(
    syntax_parser, prefix
):
    """Test that numbers with both scientific exponents and SI prefices are invalid."""
    with pytest.raises(KatParserError, match=rf"unexpected token '{prefix}'"):
        syntax_parser.parse(f"model fakefield 3.141e-2{prefix}")
