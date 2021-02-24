from io import BytesIO
from textwrap import dedent
import networkx as nx
from finesse import Model
from finesse.script.spec import KatSpec
from finesse.script.containers import (
    KatMetaToken,
    KatToken,
    KatNumberToken,
    KatStringToken,
    KatReferenceToken,
    KatBooleanToken,
    KatWhitespaceToken,
)
from finesse.script.spec import BaseSpec

# Tokens.
NEWLINE = lambda lineno, index: KatToken(lineno, index, index + 1, "NEWLINE", "\n")
SPACE = lambda lineno, start, length=1: KatWhitespaceToken(
    lineno, start, start + length, "WHITESPACE", " " * length
)
COMMENT = lambda lineno, start, value: KatToken(
    lineno, start, start + len(value), "COMMENT", value
)
LINEEND = lambda lineno, start: KatToken(lineno, start, start + 1, "NEWLINE", "\n")
NAME = lambda lineno, start, value: KatToken(
    lineno, start, start + len(value), "NAME", value
)
NUMBER = lambda lineno, start, value: KatNumberToken(
    lineno, start, start + len(value), "NUMBER", value
)
STRING = lambda lineno, start, value: KatStringToken(
    lineno, start, start + len(value), "STRING", value
)
REFERENCE = lambda lineno, start, value: KatReferenceToken(
    lineno, start, start + len(value), "REFERENCE", value
)
BOOLEAN = lambda lineno, start, value: KatBooleanToken(
    lineno, start, start + len(str(value)), "BOOLEAN", value
)
LBRACKET = lambda lineno, start: KatToken(lineno, start, start + 1, "LBRACKET", "[")
RBRACKET = lambda lineno, start: KatToken(lineno, start, start + 1, "RBRACKET", "]")
LPAREN = lambda lineno, start: KatToken(lineno, start, start + 1, "LPAREN", "(")
RPAREN = lambda lineno, start: KatToken(lineno, start, start + 1, "RPAREN", ")")
COMMA = lambda lineno, start: KatToken(lineno, start, start + 1, "COMMA", ",")
PLUS = lambda lineno, start: KatToken(lineno, start, start + 1, "PLUS", "+")
MINUS = lambda lineno, start: KatToken(lineno, start, start + 1, "MINUS", "-")
TIMES = lambda lineno, start: KatToken(lineno, start, start + 1, "TIMES", "*")
DIVIDE = lambda lineno, start: KatToken(lineno, start, start + 1, "DIVIDE", "/")
FLOORDIVIDE = lambda lineno, start: KatToken(
    lineno, start, start + 2, "FLOORDIVIDE", "//"
)
POWER = lambda lineno, start: KatToken(lineno, start, start + 2, "POWER", "**")
EQUALS = lambda lineno, start: KatToken(lineno, start, start + 1, "EQUALS", "=")

# Meta tokens.
IMPLICITLINEEND = lambda lineno, start: KatMetaToken(lineno, start, start, "NEWLINE")
ENDMARKER = lambda lineno: KatMetaToken(lineno, 1, 1, "ENDMARKER")


# Kat model.
_MODEL = Model()

# Kat spec fields. These are defined here for use in parametrized tests. Tests may also use the
# 'spec' fixture inside tests.
_SPEC = KatSpec()
BINARY_OPERATORS = _SPEC.binary_operators
UNARY_OPERATORS = _SPEC.unary_operators
CONSTANTS = _SPEC.constants
EXPRESSION_FUNCTIONS = _SPEC.expression_functions


# Names that cannot be used for elements.
RESERVED_NAMES = {*dir(_MODEL), *_SPEC.reserved_names}


def dedent_multiline(text):
    """Dedent multiline text, stripping preceding and succeeding newlines.

    This is useful for specifying multiline strings in tests without having to compensate for the
    indentation.
    """
    return dedent(text).strip()


def assert_graph_matches_def(graph, ref_definition):
    """Assert specified graph has GML representation equivalent to specified definition."""
    ref_graph = nx.read_gml(BytesIO(ref_definition.encode()))
    assert_graphs_match(graph, ref_graph)


def assert_graphs_match(graph, ref_graph):
    """Assert graphs match."""

    def stringify(item):
        """Convert graph item to string form."""
        if isinstance(item, list):
            return f"[{', '.join(stringify(i) for i in item)}]"
        return str(item)

    nodes = sorted([node for node in graph.nodes], key=lambda node: str(node))
    ref_nodes = sorted([node for node in ref_graph.nodes], key=lambda node: str(node))

    # Node names.
    assert [stringify(node) for node in nodes] == [
        stringify(node) for node in ref_nodes
    ], "Node names in graph don't match those in reference graph"

    # Node attributes.
    for node, ref_node in zip(nodes, ref_nodes):
        data = {
            stringify(key): stringify(value) for key, value in graph.nodes[node].items()
        }
        ref_data = {
            stringify(key): stringify(value)
            for key, value in ref_graph.nodes[ref_node].items()
        }
        assert (
            data == ref_data
        ), f"{node!r} attributes in graph don't match those in reference graph"

    edges = sorted(
        [edge for edge in graph.edges],
        key=lambda edge: (stringify(edge[0]), stringify(edge[1])),
    )
    ref_edges = sorted(
        [edge for edge in ref_graph.edges],
        key=lambda edge: (stringify(edge[0]), stringify(edge[1])),
    )

    # Edges.
    assert list(edges) == list(ref_edges)

    # Edge attributes.
    for edge, ref_edge in zip(edges, ref_edges):
        data = {
            stringify(key): stringify(value) for key, value in graph.edges[edge].items()
        }
        ref_data = {
            stringify(key): stringify(value)
            for key, value in ref_graph.edges[ref_edge].items()
        }
        assert (
            data == ref_data
        ), f"{edge!r} attributes in graph don't match those in reference graph"


def assert_models_equivalent(model_a, model_b):
    """Check :class:`.Model` equality.

    This checks that the two specified models are identical in a shallow way, i.e. they have
    elements with the same properties, equivalent networks, actions, etc.

    This is implemented here and not as `Model.__eq__` because :class:`.Model` must be hashable.
    """
    assert_actions_equivalent(model_a.analysis, model_b.analysis)

    assert set(model_a.elements) == set(model_b.elements)

    for el_a, el_b in zip(sorted(model_a.elements), sorted(model_b.elements)):
        assert_model_elements_equivalent(model_a.elements[el_a], model_b.elements[el_b])


def assert_model_elements_equivalent(element_a, element_b):
    """Check :class:`.ModelElement` equality.

    This is implemented here and not as `ModelElement.__eq__` because `ModelElement` must be
    hashable.
    """

    assert type(element_a) == type(element_b)
    assert element_a.name == element_a.name
    for param_a, param_b in zip(element_a.parameters, element_b.parameters):
        assert_parameters_equivalent(param_a, param_b)


def assert_parameters_equivalent(param_a, param_b, expected=None):
    """Check model parameter equality.

    This is implemented here and not as `ModelParameter.__eq__` because `ModelParameter` must be
    hashable.
    """
    assert type(param_a) == type(param_b)

    val_a = param_a.eval()
    val_b = param_b.eval()

    assert val_a == val_b

    if expected is not None:
        assert val_a == expected
        assert val_b == expected


def assert_actions_equivalent(act_a, act_b):
    """Check action equality.

    This is implemented here and not as `Action.__eq__` because `Action` must be hashable.
    """
    # TODO: compare more things.
    # Compare trees.
    assert str(act_a) == str(act_b)


class EmptyTestSpec(BaseSpec):
    """Empty specification class, used by tests."""
