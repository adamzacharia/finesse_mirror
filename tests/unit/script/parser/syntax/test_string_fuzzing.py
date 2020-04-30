"""Kat file parser string fuzzing tests."""


from hypothesis import given, assume
from hypothesis.strategies import text


@given(string=text())
def test_strings(parser, mock_parser_fakebuild, string):
    """Test that strings are correctly parsed."""
    assume('"' not in string and "'" not in string and "\n" not in string)

    assert mock_parser_fakebuild.get_args(
        parser.parse(f'model fakefield "{string}"')
    ) == ([string], {})
    assert mock_parser_fakebuild.get_args(
        parser.parse(f"model fakefield '{string}'")
    ) == ([string], {})
