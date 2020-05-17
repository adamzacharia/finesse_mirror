"""Kat file parser string fuzzing tests."""


from hypothesis import given, assume
from hypothesis.strategies import text


@given(string=text())
def test_strings(parser, nobuild_parser, string):
    """Test that strings are correctly parsed."""
    for piece in ['"', "'", "\n", "\r"]:
        assume(piece not in string)

    assert nobuild_parser.get_args(parser.parse(f'model fakefield "{string}"')) == (
        [string],
        {},
    )
    assert nobuild_parser.get_args(parser.parse(f"model fakefield '{string}'")) == (
        [string],
        {},
    )
