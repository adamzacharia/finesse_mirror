"""Kat file parser instruction syntax tests."""

import pytest
from finesse.script import KatParserError


@pytest.mark.parametrize(
    "command", ("laser l1", "laser l1 ()", "laser l1 ( )", "laser l1()")
)
def test_empty_arguments_valid(syntax_parser, command):
    """Test that empty argument lists are valid."""
    syntax_parser.parse(command)


@pytest.mark.parametrize(
    "command,message",
    (
        ("l 1", r"1"),
        ("l 1 l1", r"1"),
        ("l 1 k1=1", r"1"),
        ("l l1\npd l1.p1.o", r"'.p1.o' is not valid syntax"),
    ),
)
def test_named_statements_with_no_name_invalid(syntax_parser, command, message):
    """Test statements that require a name made with no name throw an error."""
    with pytest.raises(KatParserError, match=message):
        syntax_parser.parse(command)


@pytest.mark.parametrize(
    "command,message",
    (
        ("laser l1 (\n1", r"Unclosed '\('"),
        ("laser l1 (\n10 180 10M", r"Unclosed '\('"),
        ("laser l1 (P=1", r"Unclosed '\('"),
        ("laser l1 (\nP=10 phase=180 f=10M", r"Unclosed '\('"),
    ),
)
def test_extraneous_parentheses_invalid(syntax_parser, command, message):
    """Test unclosed parentheses throw an error."""
    with pytest.raises(KatParserError, match=message):
        syntax_parser.parse(command)


@pytest.mark.parametrize(
    "command,message",
    (
        ("modes [1", r"Unclosed '\['"),
        ("modes [1, 10", r"Unclosed '\['"),
        ("modes [1, [1, 0], [0,", r"Unclosed '\['"),
        ("modes [[", r"Unclosed '\['"),
        ("modes [[1, [[0, 0, 1]", r"Unclosed '\['"),
    ),
)
def test_extraneous_brackets_invalid(syntax_parser, command, message):
    """Test unclosed brackets throw an error."""
    with pytest.raises(KatParserError, match=message):
        syntax_parser.parse(command)


# We have to use the real parser here because the error is raised in the build step.
@pytest.mark.parametrize(
    "command,message",
    (
        ("laserl1", r"laserl1"),
        ("laserl1 P=1", r"laserl1"),
        ("laserl1 (\nP=1\n)", r"laserl1"),
        ("las", r"las"),  # mistyped 'l as', i.e. a laser called "as".
        ("las P=1", r"las"),
        ("las (\nP=1\n)", r"las"),
    ),
)
def test_namespace_and_name_together_invalid(parser, command, message):
    """Test putting the namespace and name together is invalid."""
    with pytest.raises(KatParserError, match=message):
        parser.parse(command)


@pytest.mark.parametrize(
    "command,message",
    (
        ("laser l1 P=1f=2", r"unexpected token 'f'"),
        ("laser l1 (\nP=1f=2\n)", r"unexpected token 'f'"),
        ("laser l1 P=1f=2phase=3", r"unexpected token 'f'"),
        ("laser l1 (\nP=1f=2phase=3\n)", r"unexpected token 'f'"),
        # Just in case "1f" above could be misconstrued as 1 femto, test a component with a
        # parameter that doesn't start with an SI prefix...
        ("mirror m1 R=0.9L=0.1", r"unexpected token 'L'"),
        ("mirror m1 (\nR=0.9L=0.1\n)", r"unexpected token 'L'"),
        # Delimiters.
        ("mirror m1 P=1[[1, 0], [0, 1]]", r"unexpected token '\['"),
        ("mirror m1 (1+1)(1+1)", r"unexpected token '\('"),
        ("mirror m1 [[1, 0], [0, 1]][[1, 0], [0, 1]]", r"unexpected token '\['"),
        ("mirror m1 [[1, 0], [0, 1]]P=1", r"unexpected token 'P'"),
    ),
)
def test_parameters_together_invalid(syntax_parser, command, message):
    """Test putting the parameters together is invalid."""
    with pytest.raises(KatParserError, match=message):
        syntax_parser.parse(command)
