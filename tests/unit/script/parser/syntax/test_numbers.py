"""Kat file parser number syntax tests."""

from finesse.element import Constant


def test_integers(parser, mock_parser_fakebuild):
    """Test that integers are correctly parsed."""
    assert mock_parser_fakebuild.get_args(parser.parse("model fakefield 15")) == (
        [15],
        {},
    )
    assert mock_parser_fakebuild.get_args(parser.parse("model fakefield -50505")) == (
        [-50505],
        {},
    )


def test_floats(parser, mock_parser_fakebuild):
    """Test that floats are correctly parsed."""
    assert mock_parser_fakebuild.get_args(parser.parse("model fakefield 15.151")) == (
        [15.151],
        {},
    )
    assert mock_parser_fakebuild.get_args(
        parser.parse("model fakefield -50505.0112")
    ) == ([-50505.0112], {})


def test_imaginary(parser, mock_parser_fakebuild):
    """Test that imaginary numbers are correctly parsed."""
    assert mock_parser_fakebuild.get_args(parser.parse("model fakefield 10j")) == (
        [10j],
        {},
    )
    assert mock_parser_fakebuild.get_args(parser.parse("model fakefield 1.32j")) == (
        [1.32j],
        {},
    )
    assert mock_parser_fakebuild.get_args(parser.parse("model fakefield -7.7j")) == (
        [-7.7j],
        {},
    )


def test_complex(parser, mock_parser_fakebuild):
    """Test that complex numbers are correctly parsed.

    Complex numbers get converted into expressions by the parser.
    """
    assert mock_parser_fakebuild.get_args(parser.parse("model fakefield 1.23+10j")) == (
        [Constant(1.23) + Constant(10j)],
        {},
    )

    assert mock_parser_fakebuild.get_args(
        parser.parse("model fakefield 1.23-10.6j")
    ) == ([Constant(1.23) - Constant(10.6j)], {})


def test_infinity(parser, mock_parser_fakebuild):
    """Test that infinity is correctly parsed."""
    assert mock_parser_fakebuild.get_args(parser.parse("model fakefield inf")) == (
        [float("inf")],
        {},
    )
    assert mock_parser_fakebuild.get_args(parser.parse("model fakefield +inf")) == (
        [float("inf")],
        {},
    )
    assert mock_parser_fakebuild.get_args(parser.parse("model fakefield -inf")) == (
        [float("-inf")],
        {},
    )


def test_scientific(parser, mock_parser_fakebuild):
    """Test that scientific notation is correctly parsed."""
    assert mock_parser_fakebuild.get_args(parser.parse("model fakefield 1.23e-7")) == (
        [1.23e-7],
        {},
    )
    assert mock_parser_fakebuild.get_args(parser.parse("model fakefield -1.23e-7")) == (
        [-1.23e-7],
        {},
    )
    assert mock_parser_fakebuild.get_args(parser.parse("model fakefield 1.23e+7")) == (
        [1.23e7],
        {},
    )
    assert mock_parser_fakebuild.get_args(parser.parse("model fakefield -1.23e+7")) == (
        [-1.23e7],
        {},
    )
