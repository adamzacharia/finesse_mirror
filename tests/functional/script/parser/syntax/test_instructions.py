"""Kat file parser instruction syntax tests."""

import pytest
from finesse.script import KatParserError


def test_empty_arguments_valid(parser, nobuild_parser):
    """Test that empty argument lists are valid."""
    parser.parse("laser l1")
    parser.parse("laser l1 ()")
    parser.parse("laser l1 ( )")
    parser.parse("laser l1()")


def test_components_with_no_name_invalid(parser, nobuild_parser):
    """Test components with no name throw an error."""
    with pytest.raises(KatParserError, match=r"1"):
        parser.parse("l 1")
    with pytest.raises(KatParserError, match=r"1"):
        parser.parse("l 1 l1")
    with pytest.raises(KatParserError, match=r"1"):
        parser.parse("l 1 k1=1")


def test_detectors_with_no_name_invalid(parser, nobuild_parser):
    """Test detectors with no name throw an error."""
    with pytest.raises(KatParserError, match=r"'.p1.o' is not valid syntax"):
        parser.parse(
            """
            l l1
            pd l1.p1.o
            """
        )


def test_extraneous_parentheses_invalid(parser, nobuild_parser):
    """Test unclosed parentheses throw an error."""
    with pytest.raises(KatParserError, match=r"Unclosed '\('"):
        parser.parse(
            """
            laser l1 (
                1
            """
        )
    with pytest.raises(KatParserError, match=r"Unclosed '\('"):
        parser.parse(
            """
            laser l1 (
                10 180 10M
            """
        )
    with pytest.raises(KatParserError, match=r"Unclosed '\('"):
        parser.parse(
            """
            laser l1 (P=1
            """
        )
    with pytest.raises(KatParserError, match=r"Unclosed '\('"):
        parser.parse(
            """
            laser l1 (
                P=10 phase=180 f=10M
            """
        )


def test_extraneous_brackets_invalid(parser, nobuild_parser):
    """Test unclosed brackets throw an error."""
    with pytest.raises(KatParserError, match=r"Unclosed '\['"):
        parser.parse("modes [1")
    with pytest.raises(KatParserError, match=r"Unclosed '\['"):
        parser.parse("modes [1, 10")
    with pytest.raises(KatParserError, match=r"Unclosed '\['"):
        parser.parse("modes [1, [1, 0], [0,")
    with pytest.raises(KatParserError, match=r"Unclosed '\['"):
        parser.parse("modes [[")
    with pytest.raises(KatParserError, match=r"Unclosed '\['"):
        parser.parse("modes [[1, [[0, 0, 1]")


# We have to use the real parser here because the error is raised in the build step.
def test_namespace_and_name_together_invalid(parser):
    """Test putting the namespace and name together is invalid."""
    with pytest.raises(KatParserError, match=r"laserl1"):
        parser.parse("laserl1")
    with pytest.raises(KatParserError, match=r"laserl1"):
        parser.parse("laserl1 P=1")
    with pytest.raises(KatParserError, match=r"laserl1"):
        parser.parse(
            """
            laserl1 (
                P=1
            )
            """
        )

    with pytest.raises(KatParserError, match=r"las"):
        parser.parse("las")  # mistyped 'l as', i.e. a laser called "as".
    with pytest.raises(KatParserError, match=r"las"):
        parser.parse("las P=1")
    with pytest.raises(KatParserError, match=r"las"):
        parser.parse(
            """
            las (
                P=1
            )
            """
        )


def test_parameters_together_invalid(parser, nobuild_parser):
    """Test putting the parameters together is invalid."""
    with pytest.raises(KatParserError, match=r"unexpected token 'f'"):
        parser.parse("laser l1 P=1f=2")
    with pytest.raises(KatParserError, match=r"unexpected token 'f'"):
        parser.parse(
            """
            laser l1 (
                P=1f=2
            )
            """
        )
    with pytest.raises(KatParserError, match=r"unexpected token 'f'"):
        parser.parse("laser l1 P=1f=2phase=3")
    with pytest.raises(KatParserError, match=r"unexpected token 'f'"):
        parser.parse(
            """
            laser l1 (
                P=1f=2phase=3
            )
            """
        )

    # Just in case "1f" above could be misconstrued as 1 femto, test a component with a
    # parameter that doesn't start with an SI prefix...
    with pytest.raises(KatParserError, match=r"unexpected token 'L'"):
        parser.parse("mirror m1 R=0.9L=0.1")
    with pytest.raises(KatParserError, match=r"unexpected token 'L'"):
        parser.parse(
            """
            mirror m1 (
                R=0.9L=0.1
            )
            """
        )

    with pytest.raises(KatParserError, match=r"unexpected token '\['"):
        parser.parse("fake value P=1[[1, 0], [0, 1]]")

    with pytest.raises(KatParserError, match=r"unexpected token '\('"):
        parser.parse("fake value (1+1)(1+1)")

    with pytest.raises(KatParserError, match=r"unexpected token '\['"):
        parser.parse("fake value [[1, 0], [0, 1]][[1, 0], [0, 1]]")

    with pytest.raises(KatParserError, match=r"unexpected token 'P'"):
        parser.parse("fake value [[1, 0], [0, 1]]P=1")
