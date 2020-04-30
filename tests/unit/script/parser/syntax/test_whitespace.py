"""Kat file parser whitespace syntax tests."""


def test_whitespace_doesnt_matter__single_line(parser, mock_parser_fakebuild):
    """Test single-line whitespace doesn't matter."""
    assert mock_parser_fakebuild.get_args(
        parser.parse("   model   fakefield    (    1   0  )  ")
    ) == ([1, 0], {})


def test_whitespace_doesnt_matter__multi_line(parser, mock_parser_fakebuild):
    """Test multi-line whitespace inside parentheses doesn't matter."""
    assert (
        mock_parser_fakebuild.get_args(
            parser.parse(
                """
            model fakefield (
            1
            0
        )
            """
            )
        )
        == ([1, 0], {})
    )
