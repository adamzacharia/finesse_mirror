from io import StringIO

from .containers import (
    KatElement,
    KatFunction,
    KatArgument,
    KatExpression,
    KatGroupedExpression,
    KatArray,
)
from .graph import KatNodeType
from .util import scriptsorted


class KatUnbuilder:
    def unbuild(self, node, graph):
        fobj = StringIO()
        self.unbuild_file(fobj, node, graph)
        fobj.seek(0)
        return fobj.read()

    def unbuild_file(self, fobj, node, graph):
        unparser = KatUnparser()
        unparser.unparse_file(fobj, self.item(node, graph))

    def item(self, node, graph):
        data = graph.nodes[node]
        nodetype = data["type"]

        # Create any dependent arguments.
        arguments = scriptsorted(
            [
                self.item(argument_node, graph)
                for argument_node in graph.dependent_argument_nodes(node)
            ]
        )
        # Grab any extra tokens.
        extra = scriptsorted(data.get("extra_tokens", []))

        if nodetype in KatNodeType.GENERATOR_TERMINAL_NODES:
            return data["token"]
        elif nodetype == KatNodeType.ELEMENT:
            return KatElement(
                directive=data["token"],
                arguments=arguments,
                extra=extra,
                name=data.get("name_token"),
            )
        elif nodetype == KatNodeType.FUNCTION:
            return KatFunction(
                directive=data["token"], arguments=arguments, extra=extra
            )
        elif nodetype == KatNodeType.ARGUMENT:
            return KatArgument(
                name=data.get("key_token"),
                value=self.item(graph.dependent_argument_value_node(node), graph),
                extra=data.get("extra_tokens", []),
            )
        elif nodetype == KatNodeType.GROUPED_EXPRESSION:
            expression = self.item(graph.grouped_expression_contents_node(node), graph)
            return KatGroupedExpression(expression=expression, extra=extra)
        elif nodetype == KatNodeType.EXPRESSION:
            operator = self.item(data["operator_token"], graph)
            # Arguments are already in order.
            assert len(arguments) == 2
            lhs, rhs = arguments
            return KatExpression(operator=operator, lhs=lhs, rhs=rhs)
        elif nodetype == KatNodeType.ARRAY:
            return KatArray(arguments=arguments, extra=extra)

        raise RuntimeError(f"don't know how to generate '{nodetype}'")


class KatUnparser:
    def unparse(self, container):
        fobj = StringIO()
        self.unparse_file(fobj, container)
        fobj.seek(0)
        return fobj.read()

    def unparse_file(self, fobj, container):
        untokenizer = KatUntokenizer()
        untokenizer.untokenize_file(fobj, container.sorted_tokens)


class KatUntokenizer:
    def untokenize(self, tokens):
        fobj = StringIO()
        self.untokenize_file(fobj, tokens)
        fobj.seek(0)
        return fobj.read()

    def untokenize_file(self, fobj, tokens):
        for token in tokens:
            fobj.write(token.raw_value)
