"""Test the sequence number defined for each parse call.

A sequence number is created for each parse call, and parsed items are joined to the
root node in the syntax graph by an edge with order attribute set to this number. This
allows the model elements to be later re-sorted into script order even though the parser
does not build elements into the model in that order.
"""

import pytest
from ....diff import assert_graph_matches_def


@pytest.fixture
def compiler(compiler, fake_element_cls):
    compiler.spec.register_element(
        "fake_element", {"setter": fake_element_cls, "getter": fake_element_cls}
    )
    return compiler


def test_multiple_parses_have_different_sequences(compiler, model):
    """Test that parsing KatScript into the same model multiple times results in
    different branches in the syntax graph."""
    # Graph after first parse.
    refgraph1 = """
        graph [
            directed 1
            node [
                id 0
                label "kat"
                type "GRAPH_ROOT"
            ]
            node [
                id 1
                label "kat.0"
                type "SCRIPT_ROOT"
                extra_tokens "[]"
            ]
            node [
                id 2
                label "kat.0.0"
                type "ELEMENT"
                token "'fake_element'"
                name_token "'myelement1'"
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
                target 1
                type "ARGUMENT"
                order "0"
            ]
        ]
        """
    compiler.compile("fake_element myelement1", model=model)
    assert_graph_matches_def(model.syntax_graph, refgraph1)

    # Graph after second parse.
    refgraph2 = """
        graph [
            directed 1
            node [
                id 0
                label "kat"
                type "GRAPH_ROOT"
            ]
            node [
                id 1
                label "kat.0"
                type "SCRIPT_ROOT"
                extra_tokens "[]"
            ]
            node [
                id 2
                label "kat.0.0"
                type "ELEMENT"
                token "'fake_element'"
                name_token "'myelement1'"
                extra_tokens "[' ']"
            ]
            node [
                id 3
                label "kat.1"
                type "SCRIPT_ROOT"
                extra_tokens "[]"
            ]
            node [
                id 4
                label "kat.1.0"
                type "ELEMENT"
                token "'fake_element'"
                name_token "'myelement2'"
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
                target 1
                type "ARGUMENT"
                order "0"
            ]
            edge [
                source 3
                target 0
                type "ARGUMENT"
                order "1"
            ]
            edge [
                source 4
                target 3
                type "ARGUMENT"
                order "0"
            ]
        ]
        """
    compiler.compile("fake_element myelement2", model=model)
    assert_graph_matches_def(model.syntax_graph, refgraph2)
