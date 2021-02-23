import pytest
from ...util import dedent_multiline


@pytest.fixture
def builder(builder):
    # Register an element.
    builder.spec.register_element(
        ("fake_element",), lambda a=None, b=None, c=None, d=None: None
    )

    # Register some keywords.
    builder.spec.keywords = {"E", "F", "G", "H"}

    return builder


@pytest.mark.parametrize(
    "script,graph_definition",
    (
        pytest.param(
            "fake_element myelement E F G H",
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
                        token "'E'"
                        type "KEYWORD"
                    ]
                    node [
                        id 7
                        label ".script.0.1.value"
                        token "'F'"
                        type "KEYWORD"
                    ]
                    node [
                        id 8
                        label ".script.0.2.value"
                        token "'G'"
                        type "KEYWORD"
                    ]
                    node [
                        id 9
                        label ".script.0.3.value"
                        token "'H'"
                        type "KEYWORD"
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
            id="element with 4 keywords",
        ),
    ),
)
def test_keywords(build_graph_matcher, script, graph_definition):
    build_graph_matcher(script, graph_definition)
