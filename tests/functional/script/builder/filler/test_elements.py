import pytest
from ...util import dedent_multiline


@pytest.fixture
def builder(builder):
    # Register an element.
    builder.spec.register_element(
        ("fake_element",), lambda a=None, b=None, c=None, d=None: None
    )

    return builder


@pytest.mark.parametrize(
    "script,graph_definition",
    (
        pytest.param(
            # Element with no arguments.
            "fake_element myelement",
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
                        name_token "'myelement'"
                        type "ELEMENT"
                        extra_tokens "[' ']"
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
            id="element with no arguments",
        ),
        pytest.param(
            "fake_element myelement 1 2 c=3 d=4",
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
                        name_token "'myelement'"
                        type "ELEMENT"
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
                        key_token "'c'"
                        extra_tokens "['=']"
                    ]
                    node [
                        id 5
                        label ".script.0.3"
                        type "ARGUMENT"
                        key_token "'d'"
                        extra_tokens "['=']"
                    ]
                    node [
                        id 6
                        label ".script.0.0.value"
                        token "'1'"
                        type "VALUE"
                    ]
                    node [
                        id 7
                        label ".script.0.1.value"
                        token "'2'"
                        type "VALUE"
                    ]
                    node [
                        id 8
                        label ".script.0.2.value"
                        token "'3'"
                        type "VALUE"
                    ]
                    node [
                        id 9
                        label ".script.0.3.value"
                        token "'4'"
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
            id="element with arguments",
        ),
        pytest.param(
            dedent_multiline(
                """
                fake_element myelement1
                fake_element myelement2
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
                        token "'fake_element'"
                        name_token "'myelement1'"
                        type "ELEMENT"
                        extra_tokens "[' ']"
                    ]
                    node [
                        id 2
                        label ".script.1"
                        token "'fake_element'"
                        name_token "'myelement2'"
                        type "ELEMENT"
                        extra_tokens "[' ']"
                    ]
                    edge [
                        source 1
                        target 0
                        type "ARGUMENT"
                        order "0"
                    ]
                    edge [
                        source 2
                        target 0
                        type "ARGUMENT"
                        order "1"
                    ]
                ]
                """
            ),
            id="multiple elements",
        ),
    ),
)
def test_element(build_graph_matcher, script, graph_definition):
    build_graph_matcher(script, graph_definition)
