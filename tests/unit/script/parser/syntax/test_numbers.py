"""Kat file parser number syntax tests.

Note that complex numbers and numbers with unary operators ("+" and "-") are tested in
test_expressions.py.
"""

import pytest
from finesse.script import KatParserError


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


def _test_number(fake_parser, parser, text_to_parse, expected):
    fake_parser.assert_first_arg_equals(
        parser.parse(f"model fakefield {text_to_parse}"), expected
    )


def test_integers(parser, nobuild_parser):
    """Test that integers are correctly parsed."""
    _test_number(nobuild_parser, parser, "0.", 0)
    _test_number(nobuild_parser, parser, "50505", 50505)


def test_floats(parser, nobuild_parser):
    """Test that floats are correctly parsed."""
    _test_number(nobuild_parser, parser, "0.0", 0)
    _test_number(nobuild_parser, parser, "15.151", 15.151)

    # Scientific.
    _test_number(nobuild_parser, parser, "0.e7", 0e7)
    _test_number(nobuild_parser, parser, "0.0e7", 0e7)
    _test_number(nobuild_parser, parser, "1.23e7", 1.23e7)
    _test_number(nobuild_parser, parser, "1.23e+7", 1.23e7)
    _test_number(nobuild_parser, parser, "1.23e-7", 1.23e-7)

    # Infinities.
    _test_number(nobuild_parser, parser, "inf", float("inf"))


def test_imaginary(parser, nobuild_parser):
    """Test that imaginary numbers are correctly parsed."""
    _test_number(nobuild_parser, parser, "0j", 0j)
    _test_number(nobuild_parser, parser, "0.j", 0j)
    _test_number(nobuild_parser, parser, "0.0j", 0j)
    _test_number(nobuild_parser, parser, "10j", 10j)
    _test_number(nobuild_parser, parser, "1.32j", 1.32j)

    # Scientific.
    _test_number(nobuild_parser, parser, "0e7j", 0e7j)
    _test_number(nobuild_parser, parser, "0.e7j", 0e7j)
    _test_number(nobuild_parser, parser, "0.0e7j", 0e7j)
    _test_number(nobuild_parser, parser, "1.23e7j", 1.23e7j)
    _test_number(nobuild_parser, parser, "1.23e+7j", 1.23e7j)
    _test_number(nobuild_parser, parser, "1.23e-7j", 1.23e-7j)

    # Infinities.
    _test_number(nobuild_parser, parser, "infj", complex("infj"))


def test_numbers_with_float_exponents_are_invalid(parser, nobuild_parser):
    """Test that numbers with float exponents are invalid.

    Only integer exponents are allowed by Python's :func:`float`.
    """
    with pytest.raises(KatParserError):
        parser.parse(f"model fakefield 3.141e2.2")


@pytest.mark.parametrize("prefix,exponent", SI_PREFICES.items())
def test_numbers_with_si_prefices(parser, nobuild_parser, prefix, exponent):
    """Test that numbers with SI prefices evaluate to the correct numbers."""
    _test_number(nobuild_parser, parser, f"3.141{prefix}", float(f"3.141e{exponent}"))


@pytest.mark.parametrize("prefix", SI_PREFICES)
def test_numbers_with_si_prefices_and_scientific_notation_invalid(
    parser, nobuild_parser, prefix
):
    """Test that numbers with SI prefices and scientific notation together are invalid."""
    with pytest.raises(KatParserError, match=r"unexpected token 'e'"):
        parser.parse(f"model fakefield 3.141{prefix}e-6")

    with pytest.raises(KatParserError, match=rf"unexpected token '{prefix}'"):
        parser.parse(f"model fakefield 3.141e-6{prefix}")


@pytest.mark.parametrize("fakeprefix", ("mm", "nn", "pp", "z", "o", "l", "r", "i"))
def test_numbers_with_invalid_si_prefices_invalid(parser, nobuild_parser, fakeprefix):
    """Test that numbers with invalid SI prefices cause an error."""
    # Note: we can't search the error message for exact token because e.g. 'pp' will match 'p'.
    with pytest.raises(KatParserError, match=r"unexpected token"):
        parser.parse(f"model fakefield 3.141{fakeprefix}")


@pytest.mark.parametrize("prefix", SI_PREFICES)
def test_numbers_with_scientific_exponents_and_si_prefices_invalid(
    parser, nobuild_parser, prefix
):
    """Test that numbers with both scientific exponents and SI prefices are invalid."""
    with pytest.raises(KatParserError, match=rf"unexpected token '{prefix}'"):
        parser.parse(f"model fakefield 3.141e-2{prefix}")
