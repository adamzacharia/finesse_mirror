"""Kat file parser comment syntax tests."""


def test_multiline_comments(syntax_parser):
    """Test that comments in multiline blocks are correctly parsed."""
    syntax_parser.parse(
        """
        # At the top of a file.
        # Some comments.
        # Some information.

        model fakefield (
            [0, 0]
            "string"
            5.312
        )

        # At the end of the file.
        """
    )

    syntax_parser.parse(
        """
        # After an instruction.
        model fakefield (
            [0, 0]
            "string"
            5.312
        )
        """
    )

    syntax_parser.parse(
        """
        model fakefield (
            # Before the parameters.
            [0, 0]
            "string"
            5.312
        )
        """
    )

    syntax_parser.parse(
        """
        model fakefield (
            [0, 0]   # After a parameter.
            "string"
            5.312
        )
        """
    )

    syntax_parser.parse(
        """
        model fakefield (
            [0, 0]
            "string"  # After a parameter.
            5.312
        )
        """
    )

    syntax_parser.parse(
        """
        model fakefield (
            [0, 0]
            "string"
            5.312#Right next to a parameter.
        )
        """
    )

    syntax_parser.parse(
        """
        model fakefield (
            [0, 0]
            "string"
            5.312
            # After the parameters.
        )
        """
    )

    syntax_parser.parse(
        """
        model fakefield (
            [0, 0]
            "string"
            5.312
        )
        # After an instruction.
        """
    )

    syntax_parser.parse(
        """
        model fakefield (
            # Before.
            [0, 0]
            # Between.
            "string"
            # Between.
            5.312
            # After.
        )
        """
    )


def test_multiline_comments_next_to_parameters(syntax_parser):
    """Test that comments next to parameters are correctly parsed."""
    syntax_parser.parse(
        """
        model fakefield (
            [0, 0]#comment
            "string"#comment
            5.312#comment
            (pi*2)#comment
            cos(3.141)#comment
            cos(cos(2*pi))#comment
            inf#comment
            +inf#comment
            -inf#comment
        )
        """
    )
