"""Kat file parser comment syntax tests."""


def test_multiline_comments(parser, nobuild_parser):
    """Test that comments in multiline blocks are correctly parsed."""
    parser.parse(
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

    parser.parse(
        """
        # After an instruction.
        model fakefield (
            [0, 0]
            "string"
            5.312
        )
        """
    )

    parser.parse(
        """
        model fakefield (
            # Before the parameters.
            [0, 0]
            "string"
            5.312
        )
        """
    )

    parser.parse(
        """
        model fakefield (
            [0, 0]   # After a parameter.
            "string"
            5.312
        )
        """
    )

    parser.parse(
        """
        model fakefield (
            [0, 0]
            "string"  # After a parameter.
            5.312
        )
        """
    )

    parser.parse(
        """
        model fakefield (
            [0, 0]
            "string"
            5.312#Right next to a parameter.
        )
        """
    )

    parser.parse(
        """
        model fakefield (
            [0, 0]
            "string"
            5.312
            # After the parameters.
        )
        """
    )

    parser.parse(
        """
        model fakefield (
            [0, 0]
            "string"
            5.312
        )
        # After an instruction.
        """
    )

    parser.parse(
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


def test_multiline_comments_next_to_parameters(parser, nobuild_parser):
    """Test that comments next to parameters are correctly parsed."""
    parser.parse(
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
