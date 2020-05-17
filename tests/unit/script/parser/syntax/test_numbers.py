"""Kat file parser number syntax tests.

Note that complex numbers and numbers with unary operators ("+" and "-") are tested in
test_expressions.py.
"""

import pytest
from finesse.script import KatParserError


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
        parser.parse(f"laser l1 3.141e2.2")


@pytest.mark.parametrize(
    "prefix,exponent",
    (
        # Taken from lexer NUMBER tokeniser.
        ("p", -12),
        ("n", -9),
        ("u", -6),
        ("m", -3),
        ("k", 3),
        ("M", 6),
        ("G", 9),
        ("T", 12),
    ),
)
def test_numbers_with_si_prefices(parser, nobuild_parser, prefix, exponent):
    """Test that numbers with SI prefices evaluate to the correct numbers."""
    nobuild_parser.assert_first_arg_equals(
        parser.parse(f"model fakefield 3.141{prefix}"), float(f"3.141e{exponent}")
    )


def test_numbers_with_invalid_si_prefices_invalid(parser, nobuild_parser):
    """Test that numbers with invalid SI prefices cause an error."""
    with pytest.raises(KatParserError):
        parser.parse(f"laser l1 3.141q")
    with pytest.raises(KatParserError):
        parser.parse(f"laser l1 3.141pp")
    with pytest.raises(KatParserError):
        parser.parse(f"laser l1 3.141jp")


def test_numbers_with_scientific_exponents_and_si_prefices_invalid(
    parser, nobuild_parser
):
    """Test that numbers with both scientific exponents and SI prefices are invalid."""
    with pytest.raises(KatParserError):
        parser.parse(f"laser l1 3e-2u")
    with pytest.raises(KatParserError):
        parser.parse(f"laser l1 3.141e-2p")
    with pytest.raises(KatParserError):
        parser.parse(f"laser l1 3.141e-2G")
    with pytest.raises(KatParserError):
        parser.parse(f"laser l1 3.141e-2Gj")
