"""Kat file parser error message tests."""

from functools import reduce
from string import ascii_lowercase
import pytest
from finesse.script import KatParserError
from finesse.element import ModelElement  # NOQA (used by eval())

# Maximum number of different positional argument functions to test.
NARGMAX = 5


def _make_element(nargs, nkwargs):
    """Dynamically create a model element with `nargs` arguments in addition to `name`."""
    args = list(ascii_lowercase[:nargs])
    argvstr = [str(arg) for arg in range(nargs)]

    # Add underscore to kwarg name so we don't clash with reserved keywords.
    kwargs = [f"{kwarg}_" for kwarg in ascii_lowercase[nargs : nargs + nkwargs]]
    kwargvstr = [str(kwarg) for kwarg in range(nargs, nargs + nkwargs)]
    kwarglist = [f"{kwarg}={value}" for kwarg, value in zip(kwargs, kwargvstr)]

    params = ", ".join(args + kwarglist)

    exec(
        f"class MyElement(ModelElement):\n\tdef __init__(self, name, {params}):\n\t\tsuper().__init__(name)"
    )
    return locals()["MyElement"], args, argvstr, kwargs, kwargvstr


@pytest.mark.parametrize("nargs", range(NARGMAX))
def test_correct_positional_args(parser, mock_katspec_instance, nargs):
    """Test that calling an element with the correct number of positional args is allowed."""
    # Create element with `nargs` args.
    MyElement, args, argvstr, _, _ = _make_element(nargs, 0)

    # Register an element with `nargs` positional args.
    mock_katspec_instance.register_element("myelement", MyElement)

    # Call with correct number of arguments.
    parser.parse(f"myelement myname {' '.join(argvstr)}")


@pytest.mark.parametrize(
    "nargs,nlessargs",
    # [[1, 0], [2, 0], [2, 1], [3, 0], [3, 1], [3, 2], [4, 0], [4, 1], [4, 2], [4, 3]]
    reduce(
        lambda a, b: a + b, [[[n, nless] for nless in range(n)] for n in range(NARGMAX)]
    ),
)
def test_less_required_positional_args(parser, mock_katspec_instance, nargs, nlessargs):
    """Test that calling an element with less positional args throws an error."""
    # Create element with `nargs` args.
    MyElement, _, argvstr, _, _ = _make_element(nargs, 0)

    # Register an element with `nargs` positional args.
    mock_katspec_instance.register_element("myelement", MyElement)

    # Call with less than the required numbers of arguments.
    ndiff = nargs - nlessargs

    if ndiff == 1:
        match = f"'myelement' missing {ndiff} required positional argument"
    else:
        match = f"'myelement' missing {ndiff} required positional arguments"

    # FIXME (ssl): normally I'd use pytest.raises here, but I couldn't get regex matching with
    # parentheses and f-strings to work. Start at
    # https://docs.pytest.org/en/latest/_modules/_pytest/_code/code.html#ExceptionInfo.match
    # when trying to debug this.
    try:
        parser.parse(f"myelement myname {' '.join(argvstr[:nlessargs])}")
    except KatParserError as e:
        msg = "{!r} is not in {!r}."
        assert match in str(e), msg.format(match, str(e))


@pytest.mark.parametrize(
    "nargs,nmoreargs",
    # [[0, 1], [0, 2], [0, 3], [0, 4], [0, 5], [1, 2], [1, 3], [1, 4], [1, 5], [2, 3], [2, 4],
    #  [2, 5], [3, 4], [3, 5], [4, 5]]
    reduce(
        lambda a, b: a + b,
        [[[n, n + nmore + 1] for nmore in range(NARGMAX - n)] for n in range(NARGMAX)],
    ),
)
def test_more_required_positional_args(parser, mock_katspec_instance, nargs, nmoreargs):
    """Test that calling an element with more positional args throws an error."""
    # Create element with `nargs` args.
    MyElement, args, _, _, _ = _make_element(nargs, 0)

    # Register an element with `nargs` positional args.
    mock_katspec_instance.register_element("myelement", MyElement)

    arglist = ", ".join(args)

    # Call with more than the required numbers of arguments.
    if nargs == 1:
        match = f"'myelement' takes 1 positional argument ({arglist}) but {nmoreargs} were given"
    else:
        match = (
            f"'myelement' takes {nargs} positional arguments ({arglist}) but {nmoreargs} were "
            f"given"
        )

    more_arglist = " ".join([str(arg) for arg in range(nmoreargs)])

    # FIXME (ssl): normally I'd use pytest.raises here, but I couldn't get regex matching with
    # parentheses and f-strings to work. Start at
    # https://docs.pytest.org/en/latest/_modules/_pytest/_code/code.html#ExceptionInfo.match
    # when trying to debug this.
    try:
        parser.parse(f"myelement myname {more_arglist}")
    except KatParserError as e:
        msg = "{!r} is not in {!r}."
        assert match in str(e), msg.format(match, str(e))


@pytest.mark.parametrize("nkwargs", range(NARGMAX))
def test_correct_keyword_args(parser, mock_katspec_instance, nkwargs):
    """Test that calling an element with the correct number of keyword args is allowed."""
    # Create element with `nkwargs` kwargs.
    MyElement, _, _, _, kwargvstr = _make_element(0, nkwargs)

    # Register an element with `nargs` positional args.
    mock_katspec_instance.register_element("myelement", MyElement)

    # Call with correct number of arguments.
    parser.parse(f"myelement myname {' '.join(kwargvstr)}")


@pytest.mark.parametrize(
    "nkwargs,nrightkwargs,nwrongkwargs",
    # [[0..n, 0..n (but <= first index), 0..n]]
    reduce(
        lambda a, b: a + b,
        [
            [
                [n, nright, nwrong]
                for nright in range(n + 1)
                for nwrong in range(1, NARGMAX)
            ]
            for n in range(NARGMAX)
        ],
    ),
)
def test_wrong_keyword_args(
    parser, mock_katspec_instance, nkwargs, nrightkwargs, nwrongkwargs
):
    """Test that calling an element with wrong keyword args throws an error."""
    # Create element with `nkwargs` kwargs.
    MyElement, _, _, kwargs, kwargvstr = _make_element(0, nkwargs)

    # Register an element with `nargs` positional args.
    mock_katspec_instance.register_element("myelement", MyElement)

    rightkwargs = kwargs[:nrightkwargs]
    rightkwargvstr = kwargvstr[:nrightkwargs]

    wrongkwargs = [
        f"{kwarg}_" for kwarg in ascii_lowercase[nkwargs : nkwargs + nwrongkwargs]
    ]
    wrongkwargvstr = [str(kwarg) for kwarg in range(nkwargs, nkwargs + nwrongkwargs)]

    kwarglist = [
        f"{kwarg}={value}"
        for kwarg, value in zip(
            rightkwargs + wrongkwargs, rightkwargvstr + wrongkwargvstr
        )
    ]

    match = f"'myelement' got an unexpected keyword argument '{wrongkwargs[0]}'"

    # FIXME (ssl): normally I'd use pytest.raises here, but I couldn't get regex matching with
    # parentheses and f-strings to work. Start at
    # https://docs.pytest.org/en/latest/_modules/_pytest/_code/code.html#ExceptionInfo.match
    # when trying to debug this.
    try:
        parser.parse(f"myelement myname {' '.join(kwarglist)}")
    except KatParserError as e:
        msg = "{!r} is not in {!r}."
        assert match in str(e), msg.format(match, str(e))
