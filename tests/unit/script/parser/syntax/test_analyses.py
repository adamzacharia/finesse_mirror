"""Kat file parser analysis (action tree) building tests."""

from finesse.element import FUNCTIONS


def test_script_with_single_analysis(parser, mock_parser_fakebuild):
    """Test that a kat script with a single analysis correctly parses."""
    assert (
        mock_parser_fakebuild.get_args(
            parser.parse(
                """
            analysis xaxis m1.phi lin 0 90 100 name=myxaxis
            """
            ),
            namespace="analysis",
            field="xaxis",
        )
        == (["m1.phi", "lin", 0, 90, 100], {"name": "myxaxis"})
    )
    assert (
        mock_parser_fakebuild.get_args(
            parser.parse(
                """
            analysis x2axis m1.phi lin 0 90 100 m1.phi lin -90 -180 200 name=myx2axis
            """
            ),
            namespace="analysis",
            field="x2axis",
        )
        == (
            ["m1.phi", "lin", 0, 90, 100, "m1.phi", "lin", -90, -180, 200],
            {"name": "myx2axis"},
        )
    )
    assert (
        mock_parser_fakebuild.get_args(
            parser.parse(
                """
            analysis x3axis m1.phi lin 0 90 100 m1.phi lin -90 -180 200 m1.phi log -70 160 300 name=myx3axis
            """
            ),
            namespace="analysis",
            field="x3axis",
        )
        == (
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
        )
    )


def test_script_with_nested_analysis__one_level__no_args(parser, mock_parser_fakebuild):
    """Test that a kat script with a one level nested analysis with no arguments parses correctly.

    Note: this adds `name=mynested` to the immediately prior `print_model` action, not the root
    action. Users have to use parentheses to enforce scope if they want `name=mynested` to attach
    to the root action (see test_script_with_nested_analysis__one_level__empty_args).
    """
    assert (
        mock_parser_fakebuild.get_args(
            parser.parse(
                """
            analysis xaxis m1.phi lin 0 90 100 on_complete=print_model name=mynested
            """
            ),
            namespace="analysis",
            field="xaxis",
        )
        == (
            ["m1.phi", "lin", 0, 90, 100],
            {"on_complete": ("print_model", ([], {"name": "mynested"}))},
        )
    )


def test_script_with_nested_analysis__one_level__empty_args(
    parser, mock_parser_fakebuild
):
    """Test that a kat script with a one level nested analysis with empty arguments parses \
    correctly."""
    assert (
        mock_parser_fakebuild.get_args(
            parser.parse(
                """
            analysis xaxis m1.phi lin 0 90 100 on_complete=print_model() name=mynested
            """
            ),
            namespace="analysis",
            field="xaxis",
        )
        == (
            ["m1.phi", "lin", 0, 90, 100],
            {"on_complete": ("print_model", ([], {})), "name": "mynested"},
        )
    )


def test_script_with_nested_analysis__one_level__args(parser, mock_parser_fakebuild):
    """Test that a kat script with a one level nested analysis with arguments parses correctly."""
    assert (
        mock_parser_fakebuild.get_args(
            parser.parse(
                """
            analysis xaxis m1.phi lin 0 90 100 on_complete=print_model(5.5e-9 label="mylabel") name=mynested
            """
            ),
            namespace="analysis",
            field="xaxis",
        )
        == (
            ["m1.phi", "lin", 0, 90, 100],
            {
                "on_complete": ("print_model", ([5.5e-9], {"label": "mylabel"})),
                "name": "mynested",
            },
        )
    )


def test_script_with_nested_analysis__two_siblings__args(parser, mock_parser_fakebuild):
    """Test that a kat script with a sibling nested analysis parses correctly."""
    assert (
        mock_parser_fakebuild.get_args(
            parser.parse(
                """
            analysis xaxis (
                m1.phi lin 0 90 100
                beam_trace(
                    "my beam trace"
                )
                on_step=abcd(
                    "some string"
                    3.141
                    label="abcd"
                )
                on_complete=print_model(
                    5.5e-9
                    label="mylabel"
                )
                name=mynested
            )
            """
            ),
            namespace="analysis",
            field="xaxis",
        )
        == (
            ["m1.phi", "lin", 0, 90, 100, ("beam_trace", (["my beam trace"], {}))],
            {
                "on_step": ("abcd", (["some string", 3.141], {"label": "abcd"})),
                "on_complete": ("print_model", ([5.5e-9], {"label": "mylabel"})),
                "name": "mynested",
            },
        )
    )


def test_script_with_nested_analysis__two_levels__args(parser, mock_parser_fakebuild):
    """Test that a kat script with a two level nested analysis parses correctly."""
    assert (
        mock_parser_fakebuild.get_args(
            parser.parse(
                """
            analysis xaxis (
                m1.phi lin 0 90 100
                on_step=abcd(
                    "some string"
                    3.141
                    print_model(
                        "second string"
                        9.998
                        some_field=cos(5)
                    )
                    label="abcd"
                )
                on_complete=print_model(
                    5.5e-9
                    label="mylabel"
                )
                name=mynested
            )
            """
            ),
            namespace="analysis",
            field="xaxis",
        )
        == (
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
        )
    )


def test_script_with_nested_analysis__two_levels__parameters(
    parser, mock_parser_fakebuild
):
    """Test that a kat script with a two level nested analysis with parameters parses correctly."""
    assert (
        mock_parser_fakebuild.get_args(
            parser.parse(
                """
            analysis xaxis (
                m1.phi lin 0 90 100
                on_step=abcd(
                    "some string"
                    3.141
                    xaxis(
                        m2.phi
                        log
                        1
                        1k
                        100
                    )
                    label="abcd"
                )
                on_complete=print_model(
                    5.5e-9
                    label="mylabel"
                )
                name=mynested
            )
            """
            ),
            namespace="analysis",
            field="xaxis",
        )
        == (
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
        )
    )
