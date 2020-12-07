"""Kat parser non-singular instruction tests."""

import pytest
from finesse.script import KatParserError


@pytest.mark.xfail(
    reason="Model.link() has a bug, making it depend on parsing order - see #199"
)
def test_non_singular_instructions_can_be_specified_multiple_times(parser):
    """Test that non-singular instructions can be specified multiple times."""
    parser.parse(
        """
        l l1
        signaldiode pd1
        butter F 4 lowpass 100
        amplifier G 1
        amplifier K 2
        amplifier L 3

        link l1 pd1 F G l1.amp
        link G.p2 K F.p1
        link G.p2 l1.frq
        link K.p2 L l1.frq
        """
    )


def test_singular_instructions_cannot_be_specified_multiple_times__command(parser):
    """Test that singular commands cannot be specified multiple times."""
    with pytest.raises(
        KatParserError, match=r"The instruction 'modes' can only be specified once"
    ):
        parser.parse(
            """
            modes maxtem=5
            modes odd
            modes even
            """
        )


def test_singular_instructions_cannot_be_specified_multiple_times__element(parser):
    """Test that singular elements cannot be specified multiple times."""
    with pytest.raises(
        KatParserError, match=r"The instruction 'laser l1' can only be specified once"
    ):
        parser.parse(
            """
            laser l1
            laser l1
            """
        )


def test_singular_instructions_cannot_be_specified_multiple_times__element_aliases(
    parser,
):
    """Test that singular elements cannot be specified multiple times, with different aliases.

    This tests that the parser uses the order in which the statements appear in the file to
    determine which statement is a duplicate when they both correspond to adapters with the same
    priority.
    """
    with pytest.raises(
        KatParserError, match=r"The instruction 'l l1' can only be specified once"
    ):
        parser.parse(
            """
            laser l1
            l l1
            """
        )

    with pytest.raises(
        KatParserError, match=r"The instruction 'laser l1' can only be specified once"
    ):
        parser.parse(
            """
            l l1
            laser l1
            """
        )


def test_singular_instructions_cannot_be_specified_multiple_times__out_of_build_order(
    parser,
):
    """Test that singular elements cannot be specified multiple times, out of build order.

    This tests that the error message shows the *second* line even if the kat script is defined in
    a way that the second line will be built ahead of the first line.
    """
    with pytest.raises(
        KatParserError, match=r"The instruction 'l l1' can only be specified once"
    ):
        parser.parse(
            """
            laser l1 P=&l1.P
            l l1
            """
        )
