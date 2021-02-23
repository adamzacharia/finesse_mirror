import pytest
from ...util import dedent_multiline


@pytest.fixture
def builder(builder):
    # Register an element.
    builder.spec.register_element(
        ("fake_element",), lambda a=None, b=None, c=None, d=None: None
    )

    # Register an operator.
    builder.spec.binary_operators["+"] = lambda a, b: None

    return builder


@pytest.mark.parametrize(
    "script,graph_definition",
    (
        pytest.param(
            "fake_element el1 1+2",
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
                        token "'fake_element'"
                        name_token "'el1'"
                        type "ELEMENT"
                        extra_tokens "[' ', ' ']"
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
                        type "EXPRESSION"
                        operator_token "'+'"
                    ]
                    node [
                        id 4
                        label ".script.0.0.value.0"
                        token "'1'"
                        type "VALUE"
                    ]
                    node [
                        id 5
                        label ".script.0.0.value.1"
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
                        target 3
                        type "ARGUMENT"
                        order "0"
                    ]
                    edge [
                        source 5
                        target 3
                        type "ARGUMENT"
                        order "1"
                    ]
                ]
                """
            ),
            id="1+2",
        ),
        pytest.param(
            "fake_element el1 (1)",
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
                        token "'fake_element'"
                        name_token "'el1'"
                        type "ELEMENT"
                        extra_tokens "[' ', ' ']"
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
                        type "GROUPED_EXPRESSION"
                        extra_tokens "['(', ')']"
                    ]
                    node [
                        id 4
                        label ".script.0.0.value.contents"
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
                    edge [
                        source 4
                        target 3
                        type "ARGUMENT"
                        order "0"
                    ]
                ]
                """
            ),
            id="grouped expression",
        ),
    ),
)
def test_expression(build_graph_matcher, script, graph_definition):
    build_graph_matcher(script, graph_definition)
