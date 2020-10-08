"""Kat file parser analysis (action tree) building tests."""

import pytest
from finesse.element import FUNCTIONS


@pytest.mark.parametrize(
    "statement,args,kwargs",
    (
        # Empty.
        ("analysis xaxis ()", [], {}),
        ("analysis xaxis()", [], {}),
        # Not empty.
        (
            "analysis xaxis m1.phi lin 0 90 100 name=myxaxis",
            ["m1.phi", "lin", 0, 90, 100],
            {"name": "myxaxis"},
        ),
    ),
)
def test_script_with_single_xaxis_analysis(syntax_parser, statement, args, kwargs):
    """Test that a kat script with a single xaxis analysis correctly parses."""
    result = syntax_parser.parse(statement)
    assert result["xaxis"].args == args
    assert result["xaxis"].kwargs == kwargs


@pytest.mark.parametrize(
    "statement,args,kwargs",
    (
        # Empty.
        ("analysis x2axis ()", [], {}),
        ("analysis x2axis()", [], {}),
        # Not empty.
        (
            "analysis x2axis m1.phi lin 0 90 100 m1.phi lin -90 -180 200 name=myx2axis",
            ["m1.phi", "lin", 0, 90, 100, "m1.phi", "lin", -90, -180, 200],
            {"name": "myx2axis"},
        ),
    ),
)
def test_script_with_single_x2axis_analysis(syntax_parser, statement, args, kwargs):
    """Test that a kat script with a single x2axis analysis correctly parses."""
    result = syntax_parser.parse(statement)
    assert result["x2axis"].args == args
    assert result["x2axis"].kwargs == kwargs


@pytest.mark.parametrize(
    "statement,args,kwargs",
    (
        # Empty.
        ("analysis x3axis ()", [], {}),
        ("analysis x3axis()", [], {}),
        # Not empty.
        (
            "analysis x3axis m1.phi lin 0 90 100 m1.phi lin -90 -180 200 m1.phi log -70 160 300 name=myx3axis",
            [
                "m1.phi",
                "lin",
                0,
                90,
                100,
                "m1.phi",
                "lin",
                -90,
                -180,
                200,
                "m1.phi",
                "log",
                -70,
                160,
                300,
            ],
            {"name": "myx3axis"},
        ),
    ),
)
def test_script_with_single_x3axis_analysis(syntax_parser, statement, args, kwargs):
    """Test that a kat script with a single x3axis analysis correctly parses."""
    result = syntax_parser.parse(statement)
    assert result["x3axis"].args == args
    assert result["x3axis"].kwargs == kwargs


@pytest.mark.parametrize(
    "statement,args,kwargs",
    (
        (
            "analysis xaxis m1.phi lin 0 90 100 on_complete=print_model name=mynested",
            ["m1.phi", "lin", 0, 90, 100],
            {"on_complete": ("print_model", ([], {"name": "mynested"}))},
        ),
        (
            "analysis xaxis m1.phi lin 0 90 100 on_complete=print_model() name=mynested",
            ["m1.phi", "lin", 0, 90, 100],
            {"on_complete": ("print_model", ([], {})), "name": "mynested"},
        ),
        (
            """analysis xaxis (
                m1.phi lin 0 90 100
                on_complete=print_model (
                    5.5e-9
                    label="mylabel"
                )
                name=mynested
            )""",
            ["m1.phi", "lin", 0, 90, 100],
            {
                "on_complete": ("print_model", ([5.5e-9], {"label": "mylabel"})),
                "name": "mynested",
            },
        ),
        (
            """analysis xaxis (
                m1.phi lin 0 90 100
                beam_trace(
                    "my beam trace"
                )
                on_step=abcd (
                    "some string"
                    3.141
                    label="abcd"
                )
                on_complete=print_model (
                    5.5e-9
                    label="mylabel"
                )
                name=mynested
            )""",
            ["m1.phi", "lin", 0, 90, 100, ("beam_trace", (["my beam trace"], {}))],
            {
                "on_step": ("abcd", (["some string", 3.141], {"label": "abcd"})),
                "on_complete": ("print_model", ([5.5e-9], {"label": "mylabel"})),
                "name": "mynested",
            },
        ),
        (
            """analysis xaxis (
                m1.phi lin 0 90 100
                on_step=abcd (
                    "some string"
                    3.141
                    print_model (
                        "second string"
                        9.998
                        some_field=cos(5)
                    )
                    label="abcd"
                )
                on_complete=print_model (
                    5.5e-9
                    label="mylabel"
                )
                name=mynested
            )""",
            ["m1.phi", "lin", 0, 90, 100],
            {
                "name": "mynested",
                "on_step": (
                    "abcd",
                    (
                        [
                            "some string",
                            3.141,
                            (
                                "print_model",
                                (
                                    ["second string", 9.998],
                                    {"some_field": FUNCTIONS["cos"](5)},
                                ),
                            ),
                        ],
                        {"label": "abcd"},
                    ),
                ),
                "on_complete": ("print_model", ([5.5e-9], {"label": "mylabel"})),
            },
        ),
        (
            """analysis xaxis (
                m1.phi lin 0 90 100
                on_step=abcd (
                    "some string"
                    3.141
                    xaxis (
                        m2.phi
                        log
                        1
                        1k
                        100
                    )
                    label="abcd"
                )
                on_complete=print_model (
                    5.5e-9
                    label="mylabel"
                )
                name=mynested
            )""",
            ["m1.phi", "lin", 0, 90, 100],
            {
                "name": "mynested",
                "on_step": (
                    "abcd",
                    (
                        [
                            "some string",
                            3.141,
                            ("xaxis", (["m2.phi", "log", 1, 1e3, 100], {},),),
                        ],
                        {"label": "abcd"},
                    ),
                ),
                "on_complete": ("print_model", ([5.5e-9], {"label": "mylabel"})),
            },
        ),
    ),
)
def test_script_with_nested_analysis(syntax_parser, statement, args, kwargs):
    """Test that a kat script with a one level nested analysis with no arguments parses correctly.

    Note: this adds `name=mynested` to the immediately prior `print_model` action, not the root
    action. Users have to use parentheses to enforce scope if they want `name=mynested` to attach
    to the root action.
    """
    result = syntax_parser.parse(statement)
    assert result["xaxis"].args == args
    assert result["xaxis"].kwargs == kwargs
