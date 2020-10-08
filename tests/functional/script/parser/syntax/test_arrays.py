"""Kat file parser array syntax tests."""


import pytest
from finesse.script import KatParserError
from ...data import SI_PREFICES, INTEGERS, FLOATS, IMAGINARIES


@pytest.mark.parametrize(
    "string,expected",
    (
        # Empty.
        ("[]", [[]]),
        ("[[]]", [[[]]]),
        ("[[[]]]", [[[[]]]]),
        ("[1, [[]]]", [[1, [[]]]]),
        ("[1, [[], 2]]", [[1, [[], 2]]]),
        # Single line.
        ("[0, 0]", [[0, 0]]),
        ("[1, 0] [0, 1]", [[1, 0], [0, 1]]),
        ("[1, 0] [0, 1] [0, 2]", [[1, 0], [0, 1], [0, 2]]),
        ("[[1, 0], [0, 1], [0, 2]]", [[[1, 0], [0, 1], [0, 2]]]),
        ("[[1, 0], [[0, 1]], [[0, 2]]]", [[[1, 0], [[0, 1]], [[0, 2]]]]),
        (
            "[[1, 0], [[0, 1]], [[0, 2], [3, 3]]]",
            [[[1, 0], [[0, 1]], [[0, 2], [3, 3]]]],
        ),
        # Multi line.
        (
            "(\n[[1, 0], [[0, 1]], [[0, 2], [3, 3]]]\n[[1, 0], [[0, 1]], [[0, 2], [3, 3]]]\n)",
            [
                [[1, 0], [[0, 1]], [[0, 2], [3, 3]]],
                [[1, 0], [[0, 1]], [[0, 2], [3, 3]]],
            ],
        ),
    ),
)
def test_arrays(syntax_parser, string, expected):
    result = syntax_parser.parse(f"model fakefield {string}")
    assert result["fakefield"].args == expected


@pytest.mark.parametrize("number,expected", INTEGERS + FLOATS + IMAGINARIES)
def test_array_numbers(syntax_parser, number, expected):
    """Test that numbers as array values parse correctly."""
    result = syntax_parser.parse(f"model fakefield [{number}]")
    assert result["fakefield"].args == [[expected]]


@pytest.mark.parametrize("prefix,exponent", SI_PREFICES.items())
def test_array_si_prefix_values(syntax_parser, prefix, exponent):
    """Test that numbers with SI prefices as array values parse correctly."""
    result = syntax_parser.parse(f"model fakefield [3.141{prefix}]")
    assert result["fakefield"].args == [[float(f"3.141e{exponent}")]]


@pytest.mark.parametrize(
    "expression,message",
    (
        ('["string"]', r"\"string\""),
        ('[5, "string"]', r"\"string\""),
        ('[[1, 0], "string"]', r"\"string\""),
        ('[lin, "string"]', r"lin"),  # lin is a reserved keyword.
        ("[1, a]", r"a"),
        ("[1, _]", r"_"),
        ("[1, *]", r"\*"),
    ),
)
def test_non_float_array_values_invalid(syntax_parser, expression, message):
    """Test that empty arrays are invalid."""
    with pytest.raises(KatParserError, match=message):
        syntax_parser.parse(f"model fakefield {expression}")


@pytest.mark.parametrize("expression", ("[1,]", "[1, ]", "[1, 1,]", "[1, 1, ]"))
def test_empty_after_comma_invalid(syntax_parser, expression):
    """Test that commas without following values are invalid."""
    with pytest.raises(KatParserError):
        syntax_parser.parse(f"model fakefield {expression}")
