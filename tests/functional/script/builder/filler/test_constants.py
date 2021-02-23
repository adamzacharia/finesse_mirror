import pytest
from ...util import dedent_multiline


@pytest.fixture
def builder(builder):
    # Register an element.
    builder.spec.register_element(
        ("fake_element",), lambda a=None, b=None, c=None, d=None: None
    )

    # Register some constants.
    builder.spec.constants = {
        "A": 1,
        "B": 2,
        "C": 3,
        "D": 4,
    }

    return builder


@pytest.mark.parametrize(
    "script,graph_definition",
    (
        pytest.param(
            "fake_element myelement A B C D",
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
                        type "ELEMENT"
                        token "'fake_element'"
                        name_token "'myelement'"
                        extra_tokens "[' ', ' ', ' ', ' ', ' ']"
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
                        label ".script.0.2"
                        type "ARGUMENT"
                        extra_tokens "[]"
                    ]
                    node [
                        id 5
                        label ".script.0.3"
                        type "ARGUMENT"
                        extra_tokens "[]"
                    ]
                    node [
                        id 6
                        label ".script.0.0.value"
                        token "'A'"
                        type "CONSTANT"
                    ]
                    node [
                        id 7
                        label ".script.0.1.value"
                        token "'B'"
                        type "CONSTANT"
                    ]
                    node [
                        id 8
                        label ".script.0.2.value"
                        token "'C'"
                        type "CONSTANT"
                    ]
                    node [
                        id 9
                        label ".script.0.3.value"
                        token "'D'"
                        type "CONSTANT"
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
                        target 1
                        type "ARGUMENT"
                        order "2"
                    ]
                    edge [
                        source 5
                        target 1
                        type "ARGUMENT"
                        order "3"
                    ]
                    edge [
                        source 6
                        target 2
                        type "ARGUMENT_VALUE"
                    ]
                    edge [
                        source 7
                        target 3
                        type "ARGUMENT_VALUE"
                    ]
                    edge [
                        source 8
                        target 4
                        type "ARGUMENT_VALUE"
                    ]
                    edge [
                        source 9
                        target 5
                        type "ARGUMENT_VALUE"
                    ]
                ]
                """
            ),
            id="element with 4 constants",
        ),
    ),
)
def test_constants(build_graph_matcher, script, graph_definition):
    build_graph_matcher(script, graph_definition)
