"""Kat file parser array syntax tests."""


import pytest
from finesse.script import KatParserError
from ...data import SI_PREFICES, INTEGERS, FLOATS, IMAGINARIES


def _test_array(fake_parser, parser, array, expected):
    fake_parser.assert_first_arg_equals(
        parser.parse(f"model fakefield {array}"), expected
    )


def test_arrays(parser, nobuild_parser):
    """Test that arrays are correctly parsed."""
    # Arrays as separate arguments.
    _test_array(nobuild_parser, parser, "[0, 0]", [0, 0])

    assert nobuild_parser.get_args(parser.parse("model fakefield [1, 0] [0, 1]")) == (
        [[1, 0], [0, 1]],
        {},
    )

    assert nobuild_parser.get_args(
        parser.parse("model fakefield [1, 0] [0, 1] [0, 2]")
    ) == ([[1, 0], [0, 1], [0, 2]], {})


def test_nested_arrays(parser, nobuild_parser):
    """Test that nested arrays are correctly parsed."""
    _test_array(
        nobuild_parser, parser, "[[1, 0], [0, 1], [0, 2]]", [[1, 0], [0, 1], [0, 2]]
    )
    _test_array(
        nobuild_parser,
        parser,
        "[[1, 0], [[0, 1]], [[0, 2]]]",
        [[1, 0], [[0, 1]], [[0, 2]]],
    )
    _test_array(
        nobuild_parser,
        parser,
        "[[1, 0], [[0, 1]], [[0, 2], [3, 3]]]",
        [[1, 0], [[0, 1]], [[0, 2], [3, 3]]],
    )

    assert (
        nobuild_parser.get_args(
            parser.parse(
                """
                model fakefield (
                    [[1, 0], [[0, 1]], [[0, 2], [3, 3]]]
                    [[1, 0], [[0, 1]], [[0, 2], [3, 3]]]
                )
                """
            )
        )
        == (
            [
                [[1, 0], [[0, 1]], [[0, 2], [3, 3]]],
                [[1, 0], [[0, 1]], [[0, 2], [3, 3]]],
            ],
            {},
        )
    )


@pytest.mark.parametrize("number,expected", INTEGERS)
def test_array_integer_values(parser, nobuild_parser, number, expected):
    """Test that integers as array values parse correctly."""
    _test_array(nobuild_parser, parser, f"[{number}]", [expected])


@pytest.mark.parametrize("number,expected", FLOATS)
def test_array_float_values(parser, nobuild_parser, number, expected):
    """Test that floats as array values parse correctly."""
    _test_array(nobuild_parser, parser, f"[{number}]", [expected])


@pytest.mark.parametrize("number,expected", IMAGINARIES)
def test_array_imaginary_values(parser, nobuild_parser, number, expected):
    """Test that imaginary numbers as array values parse correctly."""
    _test_array(nobuild_parser, parser, f"[{number}]", [expected])


@pytest.mark.parametrize("prefix,exponent", SI_PREFICES.items())
def test_array_si_prefix_values(parser, nobuild_parser, prefix, exponent):
    """Test that numbers with SI prefices as array values parse correctly."""
    _test_array(
        nobuild_parser, parser, f"[3.141{prefix}]", [float(f"3.141e{exponent}")]
    )


def test_empty_array_values_valid(parser, nobuild_parser):
    """Test that empty arrays are valid."""
    _test_array(nobuild_parser, parser, f"[]", [])
    _test_array(nobuild_parser, parser, f"[[]]", [[]])
    _test_array(nobuild_parser, parser, f"[[[]]]", [[[]]])
    _test_array(nobuild_parser, parser, f"[1, [[]]]", [1, [[]]])
    _test_array(nobuild_parser, parser, f"[1, [[], 2]]", [1, [[], 2]])


def test_non_float_array_values_invalid(parser, nobuild_parser):
    """Test that empty arrays are invalid."""
    with pytest.raises(KatParserError, match=r"\"string\""):
        parser.parse('model fakefield ["string"]')
    with pytest.raises(KatParserError, match=r"\"string\""):
        parser.parse('model fakefield [5, "string"]')
    with pytest.raises(KatParserError, match=r"\"string\""):
        parser.parse('model fakefield [[1, 0], "string"]')
    with pytest.raises(KatParserError, match=r"lin"):
        parser.parse('model fakefield [lin, "string"]')  # lin is a reserved keyword.
    with pytest.raises(KatParserError, match=r"a"):
        parser.parse("model fakefield [1, a]")
    with pytest.raises(KatParserError, match=r"_"):
        parser.parse("model fakefield [1, _]")
    with pytest.raises(KatParserError, match=r"\*"):
        parser.parse("model fakefield [1, *]")


def test_empty_after_comma_invalid(parser, nobuild_parser):
    """Test that commas without following values are invalid."""
    with pytest.raises(KatParserError):
        parser.parse("model fakefield [1,]")

    with pytest.raises(KatParserError):
        parser.parse("model fakefield [1, ]")

    with pytest.raises(KatParserError):
        parser.parse("model fakefield [1, 1,]")

    with pytest.raises(KatParserError):
        parser.parse("model fakefield [1, 1, ]")
