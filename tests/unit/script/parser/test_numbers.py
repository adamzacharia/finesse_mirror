"""Kat file parser number unit tests."""

import pytest
from finesse.script import KatParserError


def test_numbers_with_float_exponents_are_invalid(parser):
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
def test_numbers_with_si_prefices(parser, prefix, exponent):
    """Test that numbers with SI prefices evaluate to the correct numbers."""
    model = parser.parse(f"laser l1 3.141{prefix}")
    assert float(model.l1.P) == float(f"3.141e{exponent}")


def test_numbers_with_invalid_si_prefices_invalid(parser):
    """Test that numbers with invalid SI prefices cause an error."""
    with pytest.raises(KatParserError):
        parser.parse(f"laser l1 3.141q")
    with pytest.raises(KatParserError):
        parser.parse(f"laser l1 3.141pp")
    with pytest.raises(KatParserError):
        parser.parse(f"laser l1 3.141jp")


def test_numbers_with_scientific_exponents_and_si_prefices_invalid(parser):
    """Test that numbers with both scientific exponents and SI prefices are invalid."""
    with pytest.raises(KatParserError):
        parser.parse(f"laser l1 3e-2u")
    with pytest.raises(KatParserError):
        parser.parse(f"laser l1 3.141e-2p")
    with pytest.raises(KatParserError):
        parser.parse(f"laser l1 3.141e-2G")
    with pytest.raises(KatParserError):
        parser.parse(f"laser l1 3.141e-2Gj")
