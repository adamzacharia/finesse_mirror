import pytest
from ...util import dedent_multiline


@pytest.fixture
def builder(builder):
    # Register some elements.
    builder.spec.register_element(
        ("fake_element1",), lambda a=None, b=None, c=None, d=None: None
    )
    builder.spec.register_element(
        ("fake_element2",), lambda a=None, b=None, c=None, d=None: None
    )

    # Register some constants.
    builder.spec.constants = {"A": 1, "B": "2", "C": object, "D": lambda: "hi"}

    # Register some keywords.
    builder.spec.keywords = {"E", "F", "G", "H"}

    return builder


@pytest.mark.parametrize(
    "script,graph_definition",
    (
        pytest.param(
            dedent_multiline(
                """
                fake_element1 myelement1
                fake_element2 myelement2 myelement1.a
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
                        type "ELEMENT"
                        token "'fake_element1'"
                        name_token "'myelement1'"
                        extra_tokens "[' ']"
                    ]
                    node [
                        id 2
                        label ".script.1"
                        type "ELEMENT"
                        token "'fake_element2'"
                        name_token "'myelement2'"
                        extra_tokens "[' ', ' ']"
                    ]
                    node [
                        id 3
                        label ".script.1.0"
                        type "ARGUMENT"
                        extra_tokens "[]"
                    ]
                    node [
                        id 4
                        label ".script.1.0.value"
                        token "'myelement1.a'"
                        type "PARAMETER"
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
                    edge [
                        source 3
                        target 2
                        type "ARGUMENT"
                        order "0"
                    ]
                    edge [
                        source 4
                        target 3
                        type "ARGUMENT_VALUE"
                    ]
                    edge [
                        source 1
                        target 4
                        type "PARAMETER_DEPENDENCY"
                    ]
                ]
                """
            ),
            id="parameter between two elements",
        ),
    ),
)
def test_parameter(build_graph_matcher, script, graph_definition):
    build_graph_matcher(script, graph_definition)


@pytest.mark.parametrize(
    "script,graph_definition",
    (
        pytest.param(
            dedent_multiline(
                """
                fake_element1 myelement1
                fake_element2 myelement2 &myelement1.a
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
                        type "ELEMENT"
                        token "'fake_element1'"
                        name_token "'myelement1'"
                        extra_tokens "[' ']"
                    ]
                    node [
                        id 2
                        label ".script.1"
                        type "ELEMENT"
                        token "'fake_element2'"
                        name_token "'myelement2'"
                        extra_tokens "[' ', ' ']"
                    ]
                    node [
                        id 3
                        label ".script.1.0"
                        type "ARGUMENT"
                        extra_tokens "[]"
                    ]
                    node [
                        id 4
                        label ".script.1.0.value"
                        token "'&myelement1.a'"
                        type "PARAMETER_REFERENCE"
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
                    edge [
                        source 3
                        target 2
                        type "ARGUMENT"
                        order "0"
                    ]
                    edge [
                        source 4
                        target 3
                        type "ARGUMENT_VALUE"
                    ]
                    edge [
                        source 1
                        target 4
                        type "PARAMETER_DEPENDENCY"
                    ]
                ]
                """
            ),
            id="parameter reference between two elements",
        ),
    ),
)
def test_parameter_reference(build_graph_matcher, script, graph_definition):
    build_graph_matcher(script, graph_definition)
