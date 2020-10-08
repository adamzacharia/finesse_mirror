"""Kat file parser string fuzzing tests."""


from hypothesis import given, assume
from hypothesis.strategies import text


@given(string=text())
def test_strings(syntax_parser, string):
    """Test that strings are correctly parsed."""
    for piece in ["\n", "\r"]:
        assume(piece not in string)

    # Escape the strings to be parsed.
    single_string = string.replace("'", "\\'")
    double_string = string.replace('"', '\\"')

    result = syntax_parser.parse(f"model fakefield '{single_string}'")
    assert result["fakefield"].args == [string]
    assert result["fakefield"].kwargs == {}

    result = syntax_parser.parse(f'model fakefield "{double_string}"')
    assert result["fakefield"].args == [string]
    assert result["fakefield"].kwargs == {}
