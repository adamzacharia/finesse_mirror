"""Kat file parser multiline syntax tests."""


def test_multiline(parser, mock_parser_fakebuild):
    """Test multi-line syntax."""
    assert (
        mock_parser_fakebuild.get_args(
            parser.parse(
                """model fakefield (
                1 0
            )"""
            )
        )
        == mock_parser_fakebuild.get_args(parser.parse("model fakefield 1 0"))
    )

    assert (
        mock_parser_fakebuild.get_args(
            parser.parse(
                """model fakefield ( 1
                0
                key1=5  key2='thing'
            )"""
            )
        )
        == mock_parser_fakebuild.get_args(
            parser.parse("model fakefield 1 0 key1=5 key2='thing'")
        )
    )
