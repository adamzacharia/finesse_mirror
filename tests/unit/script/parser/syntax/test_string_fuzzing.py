"""Kat file parser string fuzzing tests."""


from hypothesis import given, assume
from hypothesis.strategies import text


@given(string=text())
def test_strings(parser, mock_parser_fakebuild, string):
    """Test that strings are correctly parsed."""
    for piece in ['"', "'", "\n", "\r"]:
        assume(piece not in string)

    assert mock_parser_fakebuild.get_args(
        parser.parse(f'model fakefield "{string}"')
    ) == ([string], {})
    assert mock_parser_fakebuild.get_args(
        parser.parse(f"model fakefield '{string}'")
    ) == ([string], {})
