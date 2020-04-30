"""Kat file parser string syntax tests."""


def test_strings(parser, mock_parser_fakebuild):
    """Test that strings are correctly parsed."""
    assert mock_parser_fakebuild.get_args(
        parser.parse('model fakefield "my string"')
    ) == (["my string"], {})
    assert mock_parser_fakebuild.get_args(
        parser.parse("model fakefield 'my string'")
    ) == (["my string"], {})

    assert mock_parser_fakebuild.get_args(
        parser.parse("model fakefield \"my string\" 'my string'")
    ) == (["my string"] * 2, {})
    assert mock_parser_fakebuild.get_args(
        parser.parse("model fakefield 'my string' \"my string\"")
    ) == (["my string"] * 2, {})

    assert mock_parser_fakebuild.get_args(
        parser.parse("model fakefield \"'my string'\"")
    ) == (["'my string'"], {})
    assert mock_parser_fakebuild.get_args(
        parser.parse("model fakefield '\"my string\"'")
    ) == (['"my string"'], {})
