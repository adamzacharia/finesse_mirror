import re
import pytest
from finesse.script.containers import KatScript, KatElement, KatArgument, KatArray
from finesse.script.exceptions import KatScriptError
from ..util import (
    NAME,
    NUMBER,
    SPACE,
    COMMA,
    LBRACKET,
    RBRACKET,
)
from ..data import SI_PREFICES, INTEGERS, FLOATS, IMAGINARIES


@pytest.mark.parametrize(
    "string,array",
    (
        # Empty.
        ("[]", KatArray(arguments=[], extra=[LBRACKET(1, 18), RBRACKET(1, 19)])),
        (
            "[[]]",
            KatArray(
                arguments=[
                    KatArray(arguments=[], extra=[LBRACKET(1, 19), RBRACKET(1, 20)])
                ],
                extra=[LBRACKET(1, 18), RBRACKET(1, 21)],
            ),
        ),
        (
            "[[[]]]",
            KatArray(
                arguments=[
                    KatArray(
                        arguments=[
                            KatArray(
                                arguments=[], extra=[LBRACKET(1, 20), RBRACKET(1, 21)]
                            )
                        ],
                        extra=[LBRACKET(1, 19), RBRACKET(1, 22)],
                    )
                ],
                extra=[LBRACKET(1, 18), RBRACKET(1, 23)],
            ),
        ),
        (
            "[1, [[]]]",
            KatArray(
                arguments=[
                    NUMBER(1, 19, "1"),
                    KatArray(
                        arguments=[
                            KatArray(
                                arguments=[], extra=[LBRACKET(1, 23), RBRACKET(1, 24)]
                            )
                        ],
                        extra=[LBRACKET(1, 22), RBRACKET(1, 25)],
                    ),
                ],
                extra=[LBRACKET(1, 18), COMMA(1, 20), SPACE(1, 21), RBRACKET(1, 26)],
            ),
        ),
        (
            "[1, [[], 2]]",
            KatArray(
                arguments=[
                    NUMBER(1, 19, "1"),
                    KatArray(
                        arguments=[
                            KatArray(
                                arguments=[], extra=[LBRACKET(1, 23), RBRACKET(1, 24)]
                            ),
                            NUMBER(1, 27, "2"),
                        ],
                        extra=[
                            LBRACKET(1, 22),
                            COMMA(1, 25),
                            SPACE(1, 26),
                            RBRACKET(1, 28),
                        ],
                    ),
                ],
                extra=[LBRACKET(1, 18), COMMA(1, 20), SPACE(1, 21), RBRACKET(1, 29)],
            ),
        ),
        (
            "[0, 0]",
            KatArray(
                arguments=[NUMBER(1, 19, "0"), NUMBER(1, 22, "0")],
                extra=[LBRACKET(1, 18), COMMA(1, 20), SPACE(1, 21), RBRACKET(1, 23)],
            ),
        ),
        (
            "[[1, 0], [0, 1], [0, 2]]",
            KatArray(
                arguments=[
                    KatArray(
                        arguments=[NUMBER(1, 20, "1"), NUMBER(1, 23, "0")],
                        extra=[
                            LBRACKET(1, 19),
                            COMMA(1, 21),
                            SPACE(1, 22),
                            RBRACKET(1, 24),
                        ],
                    ),
                    KatArray(
                        arguments=[NUMBER(1, 28, "0"), NUMBER(1, 31, "1")],
                        extra=[
                            LBRACKET(1, 27),
                            COMMA(1, 29),
                            SPACE(1, 30),
                            RBRACKET(1, 32),
                        ],
                    ),
                    KatArray(
                        arguments=[NUMBER(1, 36, "0"), NUMBER(1, 39, "2")],
                        extra=[
                            LBRACKET(1, 35),
                            COMMA(1, 37),
                            SPACE(1, 38),
                            RBRACKET(1, 40),
                        ],
                    ),
                ],
                extra=[
                    LBRACKET(1, 18),
                    COMMA(1, 25),
                    SPACE(1, 26),
                    COMMA(1, 33),
                    SPACE(1, 34),
                    RBRACKET(1, 41),
                ],
            ),
        ),
        (
            "[[1, 0], [[0, 1]], [[0, 2]]]",
            KatArray(
                arguments=[
                    KatArray(
                        arguments=[NUMBER(1, 20, "1"), NUMBER(1, 23, "0")],
                        extra=[
                            LBRACKET(1, 19),
                            COMMA(1, 21),
                            SPACE(1, 22),
                            RBRACKET(1, 24),
                        ],
                    ),
                    KatArray(
                        arguments=[
                            KatArray(
                                arguments=[NUMBER(1, 29, "0"), NUMBER(1, 32, "1")],
                                extra=[
                                    LBRACKET(1, 28),
                                    COMMA(1, 30),
                                    SPACE(1, 31),
                                    RBRACKET(1, 33),
                                ],
                            )
                        ],
                        extra=[LBRACKET(1, 27), RBRACKET(1, 34)],
                    ),
                    KatArray(
                        arguments=[
                            KatArray(
                                arguments=[NUMBER(1, 39, "0"), NUMBER(1, 42, "2")],
                                extra=[
                                    LBRACKET(1, 38),
                                    COMMA(1, 40),
                                    SPACE(1, 41),
                                    RBRACKET(1, 43),
                                ],
                            )
                        ],
                        extra=[LBRACKET(1, 37), RBRACKET(1, 44)],
                    ),
                ],
                extra=[
                    LBRACKET(1, 18),
                    COMMA(1, 25),
                    SPACE(1, 26),
                    COMMA(1, 35),
                    SPACE(1, 36),
                    RBRACKET(1, 45),
                ],
            ),
        ),
    ),
)
def test_array_single_line(parser, string, array):
    assert parser.parse(f"fake_element el1 {string}") == KatScript(
        arguments=[
            KatElement(
                directive=NAME(1, 1, "fake_element"),
                name=NAME(1, 14, "el1"),
                arguments=[KatArgument(value=array, extra=[])],
                extra=[SPACE(1, 13), SPACE(1, 17)],
            )
        ],
        extra=[],
    )


@pytest.mark.parametrize("number,_", INTEGERS + FLOATS + IMAGINARIES)
def test_array_numbers(parser, number, _):
    """Test that numbers as array values parse correctly."""
    assert parser.parse(f"fake_element el1 [{number}]") == KatScript(
        arguments=[
            KatElement(
                directive=NAME(1, 1, "fake_element"),
                name=NAME(1, 14, "el1"),
                arguments=[
                    KatArgument(
                        value=KatArray(
                            arguments=[NUMBER(1, 19, number)],
                            extra=[LBRACKET(1, 18), RBRACKET(1, 19 + len(number))],
                        ),
                        extra=[],
                    ),
                ],
                extra=[SPACE(1, 13), SPACE(1, 17)],
            )
        ],
        extra=[],
    )


@pytest.mark.parametrize("prefix,_", SI_PREFICES.items())
def test_array_si_prefix_values(parser, prefix, _):
    """Test that numbers with SI prefices as array values parse correctly."""
    number = f"3.141{prefix}"
    assert parser.parse(f"fake_element el1 [{number}]") == KatScript(
        arguments=[
            KatElement(
                directive=NAME(1, 1, "fake_element"),
                name=NAME(1, 14, "el1"),
                arguments=[
                    KatArgument(
                        value=KatArray(
                            arguments=[NUMBER(1, 19, number)],
                            extra=[LBRACKET(1, 18), RBRACKET(1, 19 + len(number))],
                        ),
                        extra=[],
                    ),
                ],
                extra=[SPACE(1, 13), SPACE(1, 17)],
            )
        ],
        extra=[],
    )


@pytest.mark.parametrize(
    "expression,error",
    (
        (
            '["string"]',
            (
                "\nline 1: string values are invalid in arrays\n"
                '-->1: fake_element el1 ["string"]\n'
                "                        ^^^^^^^^"
            ),
        ),
        (
            '[5, "string"]',
            (
                "\nline 1: string values are invalid in arrays\n"
                '-->1: fake_element el1 [5, "string"]\n'
                "                           ^^^^^^^^"
            ),
        ),
        (
            '[[1, 0], "string"]',
            (
                "\nline 1: string values are invalid in arrays\n"
                '-->1: fake_element el1 [[1, 0], "string"]\n'
                "                                ^^^^^^^^"
            ),
        ),
    ),
)
def test_string_array_values_invalid(parser, expression, error):
    """Test that non-float values in arrays are invalid."""
    with pytest.raises(KatScriptError, match=re.escape(error)):
        parser.parse(f"fake_element el1 {expression}")


@pytest.mark.parametrize(
    "expression,error",
    (
        (
            "[1,]",
            (
                "\nline 1: a value must follow a comma in an array\n"
                "-->1: fake_element el1 [1,]\n"
                "                         ^"
            ),
        ),
        (
            "[1, ]",
            (
                "\nline 1: a value must follow a comma in an array\n"
                "-->1: fake_element el1 [1, ]\n"
                "                         ^"
            ),
        ),
        (
            "[1, 1,]",
            (
                "\nline 1: a value must follow a comma in an array\n"
                "-->1: fake_element el1 [1, 1,]\n"
                "                            ^"
            ),
        ),
        (
            "[1, 1, ]",
            (
                "\nline 1: a value must follow a comma in an array\n"
                "-->1: fake_element el1 [1, 1, ]\n"
                "                            ^"
            ),
        ),
    ),
)
def test_empty_after_comma_invalid(parser, expression, error):
    """Test that commas without following values are invalid."""
    with pytest.raises(KatScriptError, match=re.escape(error)):
        parser.parse(f"fake_element el1 {expression}")
