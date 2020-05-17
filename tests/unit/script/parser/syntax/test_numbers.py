"""Kat file parser number syntax tests."""

import pytest
from finesse.script import KatParserError


def _test_number(fake_parser, parser, text_to_parse, expected):
    fake_parser.assert_first_arg_equals(
        parser.parse(f"model fakefield {text_to_parse}"), expected
    )


def test_integers(parser, nobuild_parser):
    """Test that integers are correctly parsed."""
    _test_number(nobuild_parser, parser, "0", 0)
    _test_number(nobuild_parser, parser, "+0", 0)
    _test_number(nobuild_parser, parser, "-0", 0)
    _test_number(nobuild_parser, parser, "0.", 0)
    _test_number(nobuild_parser, parser, "+0.", 0)
    _test_number(nobuild_parser, parser, "-0.", 0)
    _test_number(nobuild_parser, parser, "0.0", 0)
    _test_number(nobuild_parser, parser, "+0.0", 0)
    _test_number(nobuild_parser, parser, "-0.0", 0)
    _test_number(nobuild_parser, parser, "15", 15)
    _test_number(nobuild_parser, parser, "+15", 15)
    _test_number(nobuild_parser, parser, "-15", -15)
    _test_number(nobuild_parser, parser, "50505", 50505)
    _test_number(nobuild_parser, parser, "+50505", +50505)
    _test_number(nobuild_parser, parser, "-50505", -50505)


def test_floats(parser, nobuild_parser):
    """Test that floats are correctly parsed."""
    _test_number(nobuild_parser, parser, "15.151", 15.151)
    _test_number(nobuild_parser, parser, "-50505.0112", -50505.0112)

    # Scientific.
    _test_number(nobuild_parser, parser, "1.23e7", 1.23e7)
    _test_number(nobuild_parser, parser, "1.23e+7", 1.23e7)
    _test_number(nobuild_parser, parser, "1.23e-7", 1.23e-7)
    _test_number(nobuild_parser, parser, "+1.23e7", 1.23e7)
    _test_number(nobuild_parser, parser, "+1.23e+7", 1.23e7)
    _test_number(nobuild_parser, parser, "+1.23e-7", 1.23e-7)
    _test_number(nobuild_parser, parser, "-1.23e7", -1.23e7)
    _test_number(nobuild_parser, parser, "-1.23e+7", -1.23e7)
    _test_number(nobuild_parser, parser, "-1.23e-7", -1.23e-7)

    # Infinities.
    _test_number(nobuild_parser, parser, "inf", float("inf"))
    _test_number(nobuild_parser, parser, "+inf", float("inf"))
    _test_number(nobuild_parser, parser, "-inf", float("-inf"))


def test_imaginary(parser, nobuild_parser):
    """Test that imaginary numbers are correctly parsed."""
    _test_number(nobuild_parser, parser, "10j", 10j)
    _test_number(nobuild_parser, parser, "1.32j", 1.32j)
    _test_number(nobuild_parser, parser, "-7.7j", -7.7j)

    # Scientific.
    _test_number(nobuild_parser, parser, "1.23e7j", 1.23e7j)
    _test_number(nobuild_parser, parser, "1.23e+7j", 1.23e7j)
    _test_number(nobuild_parser, parser, "1.23e-7j", 1.23e-7j)
    _test_number(nobuild_parser, parser, "+1.23e7j", 1.23e7j)
    _test_number(nobuild_parser, parser, "+1.23e+7j", 1.23e7j)
    _test_number(nobuild_parser, parser, "+1.23e-7j", 1.23e-7j)
    _test_number(nobuild_parser, parser, "-1.23e7j", -1.23e7j)
    _test_number(nobuild_parser, parser, "-1.23e+7j", -1.23e7j)
    _test_number(nobuild_parser, parser, "-1.23e-7j", -1.23e-7j)

    # Infinities.
    _test_number(nobuild_parser, parser, "infj", complex("infj"))
    _test_number(nobuild_parser, parser, "+infj", complex("infj"))
    _test_number(nobuild_parser, parser, "-infj", complex("-infj"))


def test_complex(parser, nobuild_parser):
    """Test that complex numbers are correctly parsed."""
    _test_number(nobuild_parser, parser, "1.23+10j", 1.23 + 10j)
    _test_number(nobuild_parser, parser, "1.23-10j", 1.23 - 10j)
    _test_number(nobuild_parser, parser, "1.23+1.23j", 1.23 + 1.23j)
    _test_number(nobuild_parser, parser, "1.23-1.23j", 1.23 - 1.23j)
    _test_number(nobuild_parser, parser, "+1.23+10j", 1.23 + 10j)
    _test_number(nobuild_parser, parser, "+1.23-10j", 1.23 - 10j)
    _test_number(nobuild_parser, parser, "+1.23+1.23j", 1.23 + 1.23j)
    _test_number(nobuild_parser, parser, "+1.23-1.23j", 1.23 - 1.23j)
    _test_number(nobuild_parser, parser, "-1.23+10j", -1.23 + 10j)
    _test_number(nobuild_parser, parser, "-1.23-10j", -1.23 - 10j)
    _test_number(nobuild_parser, parser, "-1.23+1.23j", -1.23 + 1.23j)
    _test_number(nobuild_parser, parser, "-1.23-1.23j", -1.23 - 1.23j)

    # Scientific.
    _test_number(nobuild_parser, parser, "1.23e7+10j", 1.23e7 + 10j)
    _test_number(nobuild_parser, parser, "1.23e+7+10j", 1.23e7 + 10j)
    _test_number(nobuild_parser, parser, "1.23e-7+10j", 1.23e-7 + 10j)
    _test_number(nobuild_parser, parser, "1.23e7-10j", 1.23e7 - 10j)
    _test_number(nobuild_parser, parser, "1.23e+7-10j", 1.23e7 - 10j)
    _test_number(nobuild_parser, parser, "1.23e-7-10j", 1.23e-7 - 10j)
    _test_number(nobuild_parser, parser, "1.23e7+1.23j", 1.23e7 + 1.23j)
    _test_number(nobuild_parser, parser, "1.23e+7+1.23j", 1.23e7 + 1.23j)
    _test_number(nobuild_parser, parser, "1.23e-7+1.23j", 1.23e-7 + 1.23j)
    _test_number(nobuild_parser, parser, "1.23e7-1.23j", 1.23e7 - 1.23j)
    _test_number(nobuild_parser, parser, "1.23e+7-1.23j", 1.23e7 - 1.23j)
    _test_number(nobuild_parser, parser, "1.23e-7-1.23j", 1.23e-7 - 1.23j)
    _test_number(nobuild_parser, parser, "+1.23e7+10j", 1.23e7 + 10j)
    _test_number(nobuild_parser, parser, "+1.23e+7+10j", 1.23e7 + 10j)
    _test_number(nobuild_parser, parser, "+1.23e-7+10j", 1.23e-7 + 10j)
    _test_number(nobuild_parser, parser, "+1.23e7-10j", 1.23e7 - 10j)
    _test_number(nobuild_parser, parser, "+1.23e+7-10j", 1.23e7 - 10j)
    _test_number(nobuild_parser, parser, "+1.23e-7-10j", 1.23e-7 - 10j)
    _test_number(nobuild_parser, parser, "+1.23e7+1.23j", 1.23e7 + 1.23j)
    _test_number(nobuild_parser, parser, "+1.23e+7+1.23j", 1.23e7 + 1.23j)
    _test_number(nobuild_parser, parser, "+1.23e-7+1.23j", 1.23e-7 + 1.23j)
    _test_number(nobuild_parser, parser, "+1.23e7-1.23j", 1.23e7 - 1.23j)
    _test_number(nobuild_parser, parser, "+1.23e+7-1.23j", 1.23e7 - 1.23j)
    _test_number(nobuild_parser, parser, "+1.23e-7-1.23j", 1.23e-7 - 1.23j)
    _test_number(nobuild_parser, parser, "-1.23e7+10j", -1.23e7 + 10j)
    _test_number(nobuild_parser, parser, "-1.23e+7+10j", -1.23e7 + 10j)
    _test_number(nobuild_parser, parser, "-1.23e-7+10j", -1.23e-7 + 10j)
    _test_number(nobuild_parser, parser, "-1.23e7-10j", -1.23e7 - 10j)
    _test_number(nobuild_parser, parser, "-1.23e+7-10j", -1.23e7 - 10j)
    _test_number(nobuild_parser, parser, "-1.23e-7-10j", -1.23e-7 - 10j)
    _test_number(nobuild_parser, parser, "-1.23e7+1.23j", -1.23e7 + 1.23j)
    _test_number(nobuild_parser, parser, "-1.23e+7+1.23j", -1.23e7 + 1.23j)
    _test_number(nobuild_parser, parser, "-1.23e-7+1.23j", -1.23e-7 + 1.23j)
    _test_number(nobuild_parser, parser, "-1.23e7-1.23j", -1.23e7 - 1.23j)
    _test_number(nobuild_parser, parser, "-1.23e+7-1.23j", -1.23e7 - 1.23j)
    _test_number(nobuild_parser, parser, "-1.23e-7-1.23j", -1.23e-7 - 1.23j)

    # Infinities.
    _test_number(nobuild_parser, parser, "1.23+infj", complex("1.23+infj"))
    _test_number(nobuild_parser, parser, "1.23-infj", complex("1.23-infj"))
    _test_number(nobuild_parser, parser, "+1.23+infj", complex("1.23+infj"))
    _test_number(nobuild_parser, parser, "+1.23-infj", complex("1.23-infj"))
    _test_number(nobuild_parser, parser, "-1.23+infj", complex("-1.23+infj"))
    _test_number(nobuild_parser, parser, "-1.23-infj", complex("-1.23-infj"))
    _test_number(nobuild_parser, parser, "inf+infj", complex("inf+infj"))
    _test_number(nobuild_parser, parser, "inf-infj", complex("inf-infj"))
    _test_number(nobuild_parser, parser, "+inf+infj", complex("inf+infj"))
    _test_number(nobuild_parser, parser, "+inf-infj", complex("inf-infj"))
    _test_number(nobuild_parser, parser, "-inf+infj", complex("-inf+infj"))
    _test_number(nobuild_parser, parser, "-inf-infj", complex("-inf-infj"))

    # Infinities with scientific.
    _test_number(nobuild_parser, parser, "1.23e7+infj", complex("1.23e7+infj"))
    _test_number(nobuild_parser, parser, "1.23e7-infj", complex("1.23e7-infj"))
    _test_number(nobuild_parser, parser, "1.23e+7+infj", complex("1.23e7+infj"))
    _test_number(nobuild_parser, parser, "1.23e+7-infj", complex("1.23e7-infj"))
    _test_number(nobuild_parser, parser, "1.23e-7+infj", complex("1.23e-7+infj"))
    _test_number(nobuild_parser, parser, "1.23e-7-infj", complex("1.23e-7-infj"))
    _test_number(nobuild_parser, parser, "+1.23e7+infj", complex("1.23e7+infj"))
    _test_number(nobuild_parser, parser, "+1.23e7-infj", complex("1.23e7-infj"))
    _test_number(nobuild_parser, parser, "+1.23e+7+infj", complex("1.23e7+infj"))
    _test_number(nobuild_parser, parser, "+1.23e+7-infj", complex("1.23e7-infj"))
    _test_number(nobuild_parser, parser, "+1.23e-7+infj", complex("1.23e-7+infj"))
    _test_number(nobuild_parser, parser, "+1.23e-7-infj", complex("1.23e-7-infj"))
    _test_number(nobuild_parser, parser, "-1.23e7+infj", complex("-1.23e7+infj"))
    _test_number(nobuild_parser, parser, "-1.23e7-infj", complex("-1.23e7-infj"))
    _test_number(nobuild_parser, parser, "-1.23e+7+infj", complex("-1.23e7+infj"))
    _test_number(nobuild_parser, parser, "-1.23e+7-infj", complex("-1.23e7-infj"))
    _test_number(nobuild_parser, parser, "-1.23e-7+infj", complex("-1.23e-7+infj"))
    _test_number(nobuild_parser, parser, "-1.23e-7-infj", complex("-1.23e-7-infj"))
    _test_number(nobuild_parser, parser, "inf+1.23e7j", complex("inf+1.23e7j"))
    _test_number(nobuild_parser, parser, "inf-1.23e7j", complex("inf-1.23e7j"))
    _test_number(nobuild_parser, parser, "inf+1.23e+7j", complex("inf+1.23e7j"))
    _test_number(nobuild_parser, parser, "inf-1.23e+7j", complex("inf-1.23e7j"))
    _test_number(nobuild_parser, parser, "inf+1.23e-7j", complex("inf+1.23e-7j"))
    _test_number(nobuild_parser, parser, "inf-1.23e-7j", complex("inf-1.23e-7j"))
    _test_number(nobuild_parser, parser, "+inf+1.23e7j", complex("inf+1.23e7j"))
    _test_number(nobuild_parser, parser, "+inf-1.23e7j", complex("inf-1.23e7j"))
    _test_number(nobuild_parser, parser, "+inf+1.23e+7j", complex("inf+1.23e7j"))
    _test_number(nobuild_parser, parser, "+inf-1.23e+7j", complex("inf-1.23e7j"))
    _test_number(nobuild_parser, parser, "+inf+1.23e-7j", complex("inf+1.23e-7j"))
    _test_number(nobuild_parser, parser, "+inf-1.23e-7j", complex("inf-1.23e-7j"))
    _test_number(nobuild_parser, parser, "-inf+1.23e7j", complex("-inf+1.23e7j"))
    _test_number(nobuild_parser, parser, "-inf-1.23e7j", complex("-inf-1.23e7j"))
    _test_number(nobuild_parser, parser, "-inf+1.23e+7j", complex("-inf+1.23e7j"))
    _test_number(nobuild_parser, parser, "-inf-1.23e+7j", complex("-inf-1.23e7j"))
    _test_number(nobuild_parser, parser, "-inf+1.23e-7j", complex("-inf+1.23e-7j"))
    _test_number(nobuild_parser, parser, "-inf-1.23e-7j", complex("-inf-1.23e-7j"))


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
