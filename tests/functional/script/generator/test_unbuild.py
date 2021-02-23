import pytest
from finesse.script.graph import KatNodeType, KatEdgeType
from ..util import (
    NAME,
    NUMBER,
    EQUALS,
    COMMA,
    SPACE,
    LPAREN,
    RPAREN,
)


token_value_parameters = pytest.mark.parametrize(
    "token",
    (
        # Numbers.
        NUMBER(1, 1, "1"),
        # Parameters.
        NAME(1, 1, "m1.T"),
        NAME(1, 1, "&m1.T"),
        # Constants.
        NAME(1, 1, "A"),
        # Keywords.
        NAME(1, 1, "lin"),
    ),
)


@token_value_parameters
def test_value(unbuilder, graph, token):
    """Single values."""
    graph.add_node("myval", token=token, type=KatNodeType.VALUE)
    assert unbuilder.unbuild("myval", graph) == token.raw_value


@token_value_parameters
def test_argument_value(unbuilder, graph, token):
    """Positional values in arguments."""
    graph.add_node("myarg", type=KatNodeType.ARGUMENT, extra_tokens=[])
    graph.add_node("myarg.value", token=token, type=KatNodeType.VALUE)
    graph.add_edge("myarg.value", "myarg", order=0, type=KatEdgeType.ARGUMENT_VALUE)
    assert unbuilder.unbuild("myarg", graph) == token.raw_value


@pytest.mark.parametrize(
    "key_token,equals_token,value_token",
    (
        # Numbers.
        (NAME(1, 1, "a"), EQUALS(1, 2), NUMBER(1, 3, "1")),
        # Parameters.
        (NAME(1, 1, "a"), EQUALS(1, 2), NAME(1, 3, "m1.T")),
        (NAME(1, 1, "a"), EQUALS(1, 2), NAME(1, 3, "&m1.T")),
        # Constants.
        (NAME(1, 1, "a"), EQUALS(1, 2), NAME(1, 3, "A")),
        # Keywords.
        (NAME(1, 1, "a"), EQUALS(1, 2), NAME(1, 3, "lin")),
    ),
)
def test_argument_key_value(unbuilder, graph, key_token, equals_token, value_token):
    """Keyword values in arguments."""
    graph.add_node(
        "myarg",
        type=KatNodeType.ARGUMENT,
        key_token=key_token,
        extra_tokens=[equals_token],
    )
    graph.add_node("myarg.value", token=value_token, type=KatNodeType.VALUE)
    graph.add_edge("myarg.value", "myarg", order=0, type=KatEdgeType.ARGUMENT_VALUE)
    expected = "".join(
        [tok.raw_value for tok in (key_token, equals_token, value_token)]
    )
    assert unbuilder.unbuild("myarg", graph) == expected


@pytest.mark.parametrize(
    "function,arguments,extra,expected",
    (
        pytest.param(
            NAME(1, 1, "cos"),
            [NUMBER(1, 5, "1")],
            [LPAREN(1, 4), RPAREN(1, 6)],
            "cos(1)",
            id="cos(1)",
        ),
        pytest.param(
            NAME(1, 1, "cos"),
            [NUMBER(1, 5, "1"), NUMBER(1, 8, "2")],
            [LPAREN(1, 4), COMMA(1, 6), RPAREN(1, 9)],
            "cos(1,2)",
            id="cos(1,2)",
        ),
        pytest.param(
            NAME(1, 1, "cos"),
            [NUMBER(1, 5, "1"), NUMBER(1, 8, "2")],
            [LPAREN(1, 4), COMMA(1, 6), SPACE(1, 7), RPAREN(1, 9)],
            "cos(1, 2)",
            id="cos(1, 2)",
        ),
    ),
)
def test_expression_function(unbuilder, graph, function, arguments, extra, expected):
    graph.add_node(
        "myfunc", token=function, type=KatNodeType.FUNCTION, extra_tokens=extra
    )
    for order, argument in enumerate(arguments):
        arg_node = f"myfunc.{order}"
        arg_value_node = f"{arg_node}.value"
        graph.add_node(arg_node, type=KatNodeType.ARGUMENT, extra_tokens=[])
        graph.add_edge(arg_node, "myfunc", order=order, type=KatEdgeType.ARGUMENT)
        graph.add_node(arg_value_node, token=argument, type=KatNodeType.VALUE)
        graph.add_edge(arg_value_node, arg_node, type=KatEdgeType.ARGUMENT_VALUE)

    assert unbuilder.unbuild("myfunc", graph) == expected


# def test_group(unbuilder, graph):
#     graph.add_node(
#         "myelement.argument0",
#         order=0,
#         type=KatNodeType.GROUPED_EXPRESSION,
#     )
#     # Contents.
#     graph.add_node(
#         "myelement.argument0.contents",
#         token=NUMBER(1, 2, "1"),
#         type=KatNodeType.VALUE,
#     )
#     graph.add_edge(
#         "myelement.argument0.contents",
#         "myelement.argument0",
#         type=KatEdgeType.ARGUMENT,
#     )
#     # Parentheses.
#     graph.add_node(
#         "myelement.argument0.(",
#         token=LPAREN(1, 1),
#         type=KatNodeType.VALUE,
#     )
#     graph.add_edge(
#         "myelement.argument0.(",
#         "myelement.argument0",
#         type=KatEdgeType.PARENTHESIS,
#     )
#     graph.add_node(
#         "myelement.argument0.)",
#         token=RPAREN(1, 3),
#         type=KatNodeType.VALUE,
#     )
#     graph.add_edge(
#         "myelement.argument0.)",
#         "myelement.argument0",
#         type=KatEdgeType.PARENTHESIS,
#     )

#     assert unbuilder.unbuild("myelement.argument0", graph) == "(1)"


# def test_expression(unbuilder, graph):
#     graph.add_node(
#         "myelement.argument0",
#         order=0,
#         type=KatNodeType.EXPRESSION,
#     )
#     # Operator.
#     graph.add_node(
#         "myelement.argument0.op#-",
#         token=MINUS(1, 2),
#         type=KatNodeType.VALUE,
#     )
#     graph.add_edge(
#         "myelement.argument0.op#-",
#         "myelement.argument0",
#         type=KatEdgeType.EXPRESSION_OPERATOR,
#     )
#     # Left hand side.
#     graph.add_node(
#         "myelement.argument0.lhs",
#         token=NUMBER(1, 1, "1"),
#         type=KatNodeType.VALUE,
#     )
#     graph.add_edge(
#         "myelement.argument0.lhs",
#         "myelement.argument0",
#         type=KatEdgeType.ARGUMENT,
#     )
#     # Right hand side.
#     graph.add_node(
#         "myelement.argument0.rhs",
#         token=NUMBER(1, 3, "2"),
#         type=KatNodeType.VALUE,
#     )
#     graph.add_edge(
#         "myelement.argument0.rhs",
#         "myelement.argument0",
#         type=KatEdgeType.ARGUMENT,
#     )

#     assert unbuilder.unbuild("myelement.argument0", graph) == "1-2"


# def test_array(unbuilder, graph):
#     graph.add_node(
#         "myelement.argument0",
#         order=0,
#         type=KatNodeType.ARRAY,
#     )
#     # Items.
#     graph.add_node(
#         "myelement.argument0.item0",
#         token=NUMBER(1, 2, "1"),
#         type=KatNodeType.VALUE,
#     )
#     graph.add_edge(
#         "myelement.argument0.item0",
#         "myelement.argument0",
#         type=KatEdgeType.ARGUMENT,
#     )
#     graph.add_node(
#         "myelement.argument0.item1",
#         token=NUMBER(1, 4, "2"),
#         type=KatNodeType.VALUE,
#     )
#     graph.add_edge(
#         "myelement.argument0.item1",
#         "myelement.argument0",
#         type=KatEdgeType.ARGUMENT,
#     )
#     # Brackets.
#     graph.add_node(
#         "myelement.argument0.[",
#         token=LBRACKET(1, 1),
#         type=KatNodeType.VALUE,
#     )
#     graph.add_edge(
#         "myelement.argument0.[",
#         "myelement.argument0",
#         type=KatEdgeType.BRACKET,
#     )
#     graph.add_node(
#         "myelement.argument0.]",
#         token=RBRACKET(1, 5),
#         type=KatNodeType.VALUE,
#     )
#     graph.add_edge(
#         "myelement.argument0.]",
#         "myelement.argument0",
#         type=KatEdgeType.BRACKET,
#     )

#     assert unbuilder.unbuild("myelement.argument0", graph) == "[1, 2]"


# def test_statement(unbuilder, graph):
#     graph.add_node(
#         "myelement",
#         type=KatNodeType.DIRECTIVE,
#         token=NAME(1, 1, "fake_element"),
#         name_token=NAME(1, 14, "myelement"),
#     )

#     assert unbuilder.unbuild("myelement", graph) == "fake_element myelement"


# def test_statement_with_arguments(unbuilder, graph):
#     """fake_element myelement A (1+2)"""
#     graph.add_node(
#         "myelement",
#         type=KatNodeType.DIRECTIVE,
#         token=NAME(1, 1, "fake_element"),
#         name_token=NAME(1, 14, "myelement"),
#     )
#     # Argument 0: constant.
#     graph.add_node(
#         "myelement.argument0",
#         order=0,
#         token=NAME(1, 24, "A"),
#         type=KatNodeType.CONSTANT,
#     )
#     graph.add_edge(
#         "myelement.argument0",
#         "myelement",
#         type=KatEdgeType.DIRECTIVE_ARG,
#     ),
#     # Argument 1: group containing expression.
#     graph.add_node(
#         "myelement.argument1",
#         order=1,
#         type=KatNodeType.GROUPED_EXPRESSION,
#     )
#     graph.add_edge(
#         "myelement.argument1",
#         "myelement",
#         type=KatEdgeType.DIRECTIVE_ARG,
#     )
#     graph.add_node(
#         "myelement.argument1.(",
#         token=LPAREN(1, 26),
#         type=KatNodeType.VALUE,
#     )
#     graph.add_edge(
#         "myelement.argument1.(",
#         "myelement.argument1",
#         type=KatEdgeType.PARENTHESIS,
#     )
#     graph.add_node(
#         "myelement.argument1.)",
#         token=RPAREN(1, 30),
#         type=KatNodeType.VALUE,
#     )
#     graph.add_edge(
#         "myelement.argument1.)",
#         "myelement.argument1",
#         type=KatEdgeType.PARENTHESIS,
#     )
#     graph.add_node(
#         "myelement.argument1.contents",
#         type=KatNodeType.EXPRESSION,
#     )
#     graph.add_edge(
#         "myelement.argument1.contents",
#         "myelement.argument1",
#         type=KatEdgeType.ARGUMENT,
#     )
#     graph.add_node(
#         "myelement.argument1.contents.op#+",
#         token=PLUS(1, 28),
#         type=KatNodeType.VALUE,
#     )
#     graph.add_edge(
#         "myelement.argument1.contents.op#+",
#         "myelement.argument1.contents",
#         type=KatEdgeType.EXPRESSION_OPERATOR,
#     )
#     graph.add_node(
#         "myelement.argument1.contents.lhs",
#         token=NUMBER(1, 27, "1"),
#         type=KatNodeType.VALUE,
#     )
#     graph.add_edge(
#         "myelement.argument1.contents.lhs",
#         "myelement.argument1.contents",
#         type=KatEdgeType.ARGUMENT,
#     )
#     graph.add_node(
#         "myelement.argument1.contents.rhs",
#         token=NUMBER(1, 29, "2"),
#         type=KatNodeType.VALUE,
#     )
#     graph.add_edge(
#         "myelement.argument1.contents.rhs",
#         "myelement.argument1.contents",
#         type=KatEdgeType.ARGUMENT,
#     )

#     assert unbuilder.unbuild("myelement", graph) == "fake_element myelement A (1+2)"


# def test_statement_with_nested_arguments(unbuilder, graph):
#     """Nested statement.

#     fake_element myelement (
#         fake_analysis (
#             1
#         )
#     )
#     """
#     graph.add_node(
#         "myelement",
#         type=KatNodeType.DIRECTIVE,
#         token=NAME(1, 1, "fake_element"),
#         name_token=NAME(1, 14, "myelement"),
#     )
#     # Argument 0: directive.
#     graph.add_node(
#         "myelement.argument0",
#         order=0,
#         token=NAME(2, 4, "fake_analysis"),
#         type=KatNodeType.DIRECTIVE,
#     )
#     graph.add_edge(
#         "myelement.argument0",
#         "myelement",
#         type=KatEdgeType.DIRECTIVE_ARG,
#     ),
#     graph.add_node(
#         "myelement.(",
#         token=MULTILINESTART(1, 24),
#         type=KatNodeType.VALUE,
#     )
#     graph.add_edge(
#         "myelement.(",
#         "myelement",
#         type=KatEdgeType.PARENTHESIS,
#     )
#     graph.add_node(
#         "myelement.)",
#         token=MULTILINEEND(5, 1),
#         type=KatNodeType.VALUE,
#     )
#     graph.add_edge(
#         "myelement.)",
#         "myelement",
#         type=KatEdgeType.PARENTHESIS,
#     )
#     # Argument 0 argument 0: number.
#     graph.add_node(
#         "myelement.argument0.argument0",
#         order=0,
#         token=NUMBER(3, 8, "1"),
#         type=KatNodeType.VALUE
#     )
#     graph.add_edge(
#         "myelement.argument0.argument0",
#         "myelement.argument0",
#         type=KatEdgeType.DIRECTIVE_ARG
#     )
#     graph.add_node(
#         "myelement.argument0.(",
#         token=MULTILINESTART(2, 18),
#         type=KatNodeType.VALUE,
#     )
#     graph.add_edge(
#         "myelement.argument0.(",
#         "myelement.argument0",
#         type=KatEdgeType.PARENTHESIS,
#     )
#     graph.add_node(
#         "myelement.argument0.)",
#         token=MULTILINEEND(4, 4),
#         type=KatNodeType.VALUE,
#     )
#     graph.add_edge(
#         "myelement.argument0.)",
#         "myelement.argument0",
#         type=KatEdgeType.PARENTHESIS,
#     )

#     assert unbuilder.unbuild("myelement", graph) == dedent_multiline(
#         """
#         fake_element myelement (
#             fake_analysis (
#                 1
#             )
#         )
#         """
#     )
