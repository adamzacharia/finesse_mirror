"""Kat file parser array syntax tests."""


import pytest
from finesse.script import KatParserError


def test_arrays(parser, mock_parser_fakebuild):
    """Test that arrays are correctly parsed."""
    # Arrays as separate arguments.
    assert mock_parser_fakebuild.get_args(parser.parse("model fakefield [0, 0]")) == (
        [[0, 0]],
        {},
    )
    assert mock_parser_fakebuild.get_args(
        parser.parse("model fakefield [1, 0] [0, 1]")
    ) == ([[1, 0], [0, 1]], {})
    assert mock_parser_fakebuild.get_args(
        parser.parse("model fakefield [1, 0] [0, 1] [0, 2]")
    ) == ([[1, 0], [0, 1], [0, 2]], {})

    # Nested arrays.
    assert mock_parser_fakebuild.get_args(
        parser.parse("model fakefield [[1, 0], [0, 1], [0, 2]]")
    ) == ([[[1, 0], [0, 1], [0, 2]]], {})
    assert mock_parser_fakebuild.get_args(
        parser.parse("model fakefield [[1, 0], [[0, 1]], [[0, 2]]]")
    ) == ([[[1, 0], [[0, 1]], [[0, 2]]]], {})
    assert mock_parser_fakebuild.get_args(
        parser.parse("model fakefield [[1, 0], [[0, 1]], [[0, 2], [3, 3]]]")
    ) == ([[[1, 0], [[0, 1]], [[0, 2], [3, 3]]]], {})
    assert (
        mock_parser_fakebuild.get_args(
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


def test_empty_array_values_valid(parser, mock_parser_fakebuild):
    """Test that empty arrays are valid."""
    assert mock_parser_fakebuild.get_args(parser.parse("model fakefield []")) == (
        [[]],
        {},
    )


def test_non_float_array_values_invalid(parser, mock_parser_fakebuild):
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
    with pytest.raises(KatParserError, match=r"cos\(5\)"):
        parser.parse("model fakefield [cos(5)]")
