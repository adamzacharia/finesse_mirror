import pytest
from ...util import dedent_multiline


@pytest.fixture
def builder(builder):
    # Register a command.
    builder.spec.register_command(
        ("fake_command",),
        lambda a=None, b=None, c=None, d=None: None,
        {"singular": True, "callspec": {}},
    )

    return builder


@pytest.mark.parametrize(
    "script,graph_definition",
    (
        pytest.param(
            "fake_command()",
            dedent_multiline(
                """
                graph [
                    directed 1
                    node [
                        id 0
                        label ".script"
                        type "ROOT"
                        extra_tokens "[]"
                    ]
                    node [
                        id 1
                        label ".script.0"
                        token "'fake_command'"
                        type "FUNCTION"
                        extra_tokens "['(', ')']"
                    ]
                    edge [
                        source 1
                        target 0
                        type "ARGUMENT"
                        order "0"
                    ]
                ]
                """
            ),
            id="function with no arguments",
        ),
        pytest.param(
            "fake_command(1)",
            dedent_multiline(
                """
                graph [
                    directed 1
                    node [
                        id 0
                        label ".script"
                        type "ROOT"
                        extra_tokens "[]"
                    ]
                    node [
                        id 1
                        label ".script.0"
                        token "'fake_command'"
                        type "FUNCTION"
                        extra_tokens "['(', ')']"
                    ]
                    node [
                        id 2
                        label ".script.0.0"
                        type "ARGUMENT"
                        extra_tokens "[]"
                    ]
                    node [
                        id 3
                        label ".script.0.0.value"
                        token "'1'"
                        type "VALUE"
                    ]
                    edge [
                        source 1
                        target 0
                        type "ARGUMENT"
                        order "0"
                    ]
                    edge [
                        source 2
                        target 1
                        type "ARGUMENT"
                        order "0"
                    ]
                    edge [
                        source 3
                        target 2
                        type "ARGUMENT_VALUE"
                    ]
                ]
                """
            ),
            id="function with 1 argument",
        ),
        pytest.param(
            "fake_command(1, 2)",
            dedent_multiline(
                """
                graph [
                    directed 1
                    node [
                        id 0
                        label ".script"
                        type "ROOT"
                        extra_tokens "[]"
                    ]
                    node [
                        id 1
                        label ".script.0"
                        token "'fake_command'"
                        type "FUNCTION"
                        extra_tokens "['(', ',', ' ', ')']"
                    ]
                    node [
                        id 2
                        label ".script.0.0"
                        type "ARGUMENT"
                        extra_tokens "[]"
                    ]
                    node [
                        id 3
                        label ".script.0.1"
                        type "ARGUMENT"
                        extra_tokens "[]"
                    ]
                    node [
                        id 4
                        label ".script.0.0.value"
                        token "'1'"
                        type "VALUE"
                    ]
                    node [
                        id 5
                        label ".script.0.1.value"
                        token "'2'"
                        type "VALUE"
                    ]
                    edge [
                        source 1
                        target 0
                        type "ARGUMENT"
                        order "0"
                    ]
                    edge [
                        source 2
                        target 1
                        type "ARGUMENT"
                        order "0"
                    ]
                    edge [
                        source 3
                        target 1
                        type "ARGUMENT"
                        order "1"
                    ]
                    edge [
                        source 4
                        target 2
                        type "ARGUMENT_VALUE"
                    ]
                    edge [
                        source 5
                        target 3
                        type "ARGUMENT_VALUE"
                    ]
                ]
                """
            ),
            id="function with 2 arguments",
        ),
        pytest.param(
            "fake_command(fake_command(3))",
            dedent_multiline(
                """
                graph [
                    directed 1
                    node [
                        id 0
                        label ".script"
                        type "ROOT"
                        extra_tokens "[]"
                    ]
                    node [
                        id 1
                        label ".script.0"
                        token "'fake_command'"
                        type "FUNCTION"
                        extra_tokens "['(', ')']"
                    ]
                    node [
                        id 2
                        label ".script.0.0"
                        type "ARGUMENT"
                        extra_tokens "[]"
                    ]
                    node [
                        id 3
                        label ".script.0.0.value"
                        token "'fake_command'"
                        type "FUNCTION"
                        extra_tokens "['(', ')']"
                    ]
                    node [
                        id 4
                        label ".script.0.0.value.0"
                        type "ARGUMENT"
                        extra_tokens "[]"
                    ]
                    node [
                        id 5
                        label ".script.0.0.value.0.value"
                        token "'3'"
                        type "VALUE"
                    ]
                    edge [
                        source 1
                        target 0
                        type "ARGUMENT"
                        order "0"
                    ]
                    edge [
                        source 2
                        target 1
                        type "ARGUMENT"
                        order "0"
                    ]
                    edge [
                        source 3
                        target 2
                        type "ARGUMENT_VALUE"
                    ]
                    edge [
                        source 4
                        target 3
                        type "ARGUMENT"
                        order "0"
                    ]
                    edge [
                        source 5
                        target 4
                        type "ARGUMENT_VALUE"
                    ]
                ]
                """,
            ),
            id="function with nested function argument",
        ),
        pytest.param(
            dedent_multiline(
                """
                fake_command(
                    fake_command(3)
                )
                """
            ),
            dedent_multiline(
                """
                graph [
                    directed 1
                    node [
                        id 0
                        label ".script"
                        type "ROOT"
                        extra_tokens "[]"
                    ]
                    node [
                        id 1
                        label ".script.0"
                        token "'fake_command'"
                        type "FUNCTION"
                        extra_tokens "['(', '\\n', '    ', '\\n', ')']"
                    ]
                    node [
                        id 2
                        label ".script.0.0"
                        type "ARGUMENT"
                        extra_tokens "[]"
                    ]
                    node [
                        id 3
                        label ".script.0.0.value"
                        token "'fake_command'"
                        type "FUNCTION"
                        extra_tokens "['(', ')']"
                    ]
                    node [
                        id 4
                        label ".script.0.0.value.0"
                        type "ARGUMENT"
                        extra_tokens "[]"
                    ]
                    node [
                        id 5
                        label ".script.0.0.value.0.value"
                        token "'3'"
                        type "VALUE"
                    ]
                    edge [
                        source 1
                        target 0
                        type "ARGUMENT"
                        order "0"
                    ]
                    edge [
                        source 2
                        target 1
                        type "ARGUMENT"
                        order "0"
                    ]
                    edge [
                        source 3
                        target 2
                        type "ARGUMENT_VALUE"
                    ]
                    edge [
                        source 4
                        target 3
                        type "ARGUMENT"
                        order "0"
                    ]
                    edge [
                        source 5
                        target 4
                        type "ARGUMENT_VALUE"
                    ]
                ]
                """,
            ),
            id="function with nested function argument across multiple lines",
        ),
        pytest.param(
            dedent_multiline(
                """
                fake_command(1)
                fake_command(2)
                """
            ),
            dedent_multiline(
                """
                graph [
                    directed 1
                    node [
                        id 0
                        label ".script"
                        type "ROOT"
                        extra_tokens "['\\n']"
                    ]
                    node [
                        id 1
                        label ".script.0"
                        token "'fake_command'"
                        type "FUNCTION"
                        extra_tokens "['(', ')']"
                    ]
                    node [
                        id 2
                        label ".script.0.0"
                        type "ARGUMENT"
                        extra_tokens "[]"
                    ]
                    node [
                        id 3
                        label ".script.0.0.value"
                        token "'1'"
                        type "VALUE"
                    ]
                    node [
                        id 4
                        label ".script.1"
                        token "'fake_command'"
                        type "FUNCTION"
                        extra_tokens "['(', ')']"
                    ]
                    node [
                        id 5
                        label ".script.1.0"
                        type "ARGUMENT"
                        extra_tokens "[]"
                    ]
                    node [
                        id 6
                        label ".script.1.0.value"
                        token "'2'"
                        type "VALUE"
                    ]
                    edge [
                        source 1
                        target 0
                        type "ARGUMENT"
                        order "0"
                    ]
                    edge [
                        source 2
                        target 1
                        type "ARGUMENT"
                        order "0"
                    ]
                    edge [
                        source 3
                        target 2
                        type "ARGUMENT_VALUE"
                    ]
                    edge [
                        source 4
                        target 0
                        type "ARGUMENT"
                        order "1"
                    ]
                    edge [
                        source 5
                        target 4
                        type "ARGUMENT"
                        order "0"
                    ]
                    edge [
                        source 6
                        target 5
                        type "ARGUMENT_VALUE"
                    ]
                ]
                """
            ),
            id="multiple functions",
        ),
    ),
)
def test_function(build_graph_matcher, script, graph_definition):
    build_graph_matcher(script, graph_definition)
