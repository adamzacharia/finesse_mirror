# Can remove once Finesse requires at least Python 3.9.
from __future__ import annotations

from enum import auto, Flag
import networkx as nx


class KatNodeType(Flag):
    ROOT = auto()

    # Containers.
    ELEMENT = auto()
    FUNCTION = auto()
    ARGUMENT = auto()
    EXPRESSION = auto()
    GROUPED_EXPRESSION = auto()
    ARRAY = auto()

    # Terminals.
    VALUE = auto()
    PARAMETER = auto()
    PARAMETER_REFERENCE = auto()
    CONSTANT = auto()
    KEYWORD = auto()

    # Directive types.
    DIRECTIVE_NODES = ELEMENT | FUNCTION

    # Dependent types.
    DEPENDENT_NODES = PARAMETER | PARAMETER_REFERENCE

    # Nodes that don't have any further (incoming) dependencies. The compiler and generator terminal
    # nodes are slightly different due to the handling of references.
    COMPILER_TERMINAL_NODES = VALUE | KEYWORD
    GENERATOR_TERMINAL_NODES = (
        VALUE | KEYWORD | CONSTANT | PARAMETER | PARAMETER_REFERENCE
    )

    def __str__(self):
        return self.name


class KatEdgeType(Flag):
    ARGUMENT = auto()
    ARGUMENT_VALUE = auto()
    # Dependent parameter values/references.
    PARAMETER_DEPENDENCY = auto()

    def __str__(self):
        return self.name


class KatGraph(nx.DiGraph):
    """Kat script graph."""

    ROOT_NODE_NAME = ".script"

    def is_tree(self):
        return nx.is_tree(self)

    def root_directive_graph(self):
        return self.subgraph(self.root_directive_nodes())

    def item(self, node):
        from .generator import KatUnbuilder

        unbuilder = KatUnbuilder()
        return unbuilder.item(node, self)

    def _node_view(self, nodes, data=False, default=None):
        """Return a node view in the same way that calling :class:`nx.DiGraph.nodes` would."""
        nodegraph = self.subgraph(nodes)
        if data is False:
            return nodegraph.nodes
        return nx.reportviews.NodeDataView(nodegraph.nodes, data, default)

    def _in_edge_view(self, edges, data=False, default=None):
        edgegraph = self.edge_subgraph(edges)
        if data is False:
            return edgegraph.edges
        return nx.reportviews.InEdgeView(edgegraph).data(data=data, default=default)

    def _out_edge_view(self, edges, data=False, default=None):
        edgegraph = self.edge_subgraph(edges)
        if data is False:
            return edgegraph.edges
        return nx.reportviews.OutEdgeView(edgegraph).data(data=data, default=default)

    def nodes_by_node_type(self, node_type, **kwargs):
        """Get nodes by type, with optional data."""
        return self._node_view(
            [
                node
                for node, ntype in self.nodes(data="type")
                if ntype and ntype in node_type
            ],
            **kwargs,
        )

    def in_edges_by_edge_type(self, node, edge_types, **kwargs):
        return self._in_edge_view(
            [
                (u, v)
                for u, v, edge_type in self.in_edges(node, data="type")
                if edge_type and edge_type in edge_types
            ],
            **kwargs,
        )

    def out_edges_by_edge_type(self, node, edge_types, **kwargs):
        return self._out_edge_view(
            [
                (u, v)
                for u, v, edge_type in self.out_edges(node, data="type")
                if edge_type and edge_type in edge_types
            ],
            **kwargs,
        )

    def in_edge_source_nodes_by_edge_type(self, node, edge_types, **kwargs):
        edges = self.in_edges_by_edge_type(node, edge_types)
        return self._node_view([edge[0] for edge in edges], **kwargs)

    def root_argument_edges(self, **kwargs):
        return self.in_edges_by_edge_type(
            self.ROOT_NODE_NAME, KatEdgeType.ARGUMENT, **kwargs
        )

    def directive_nodes(self, **kwargs):
        """All directive nodes."""
        return self.nodes_by_node_type(KatNodeType.DIRECTIVE_NODES, **kwargs)

    def root_directive_nodes(self, **kwargs):
        # Return nodes that are a DIRECTIVE_NODES type but don't have outgoing edges
        # (dependencies) of type ARGUMENT_VALUE which would indicate they are not a root directive.
        return self.in_edge_source_nodes_by_edge_type(
            self.ROOT_NODE_NAME, KatEdgeType.ARGUMENT, **kwargs
        )

    def dependent_nodes(self, node, **kwargs):
        return self._node_view([source for source, _ in self.in_edges(node)], **kwargs)

    def dependent_argument_nodes(self, node, **kwargs):
        return self.in_edge_source_nodes_by_edge_type(
            node, KatEdgeType.ARGUMENT, **kwargs
        )

    def arguments_are_terminals(self, node):
        """Check if the arguments of the specified node have no further dependencies.

        A node's arguments are dependencyless if their argument values have no incoming edges and
        are a terminal type.
        """
        dependencies = self.dependent_argument_nodes(node)

        if dependencies:
            return all(self.arguments_are_terminals(dep) for dep in dependencies)

        value_node = self.dependent_argument_value_node(node)
        if self.nodes[value_node][
            "type"
        ] not in KatNodeType.COMPILER_TERMINAL_NODES or self.in_edges(value_node):
            return False

        return True

    def argument_node_order(self, node):
        edges = self.out_edges_by_edge_type(node, KatEdgeType.ARGUMENT, data="order")
        if (nedges := len(edges)) != 1:
            raise RuntimeError(f"expected 1 argument edge, got {nedges}")
        _, __, order = next(iter(edges))
        return order

    def argument_nodes(self, node, sort=True):
        nodes = self.dependent_argument_nodes(node)
        return sorted(nodes, key=self.argument_node_order)

    def dependent_argument_value_node(self, node, **kwargs):
        nodes = self.in_edge_source_nodes_by_edge_type(
            node, KatEdgeType.ARGUMENT_VALUE, **kwargs
        )

        if (nnodes := len(nodes)) != 1:
            raise RuntimeError(f"expected 1 argument value node, got {nnodes}")

        return next(iter(nodes))

    def function_func_node(self, function_node, **kwargs):
        nodes = self.in_edge_source_nodes_by_edge_type(
            function_node, KatEdgeType.FUNCTION_CALLABLE, **kwargs
        )

        if (ncallable := len(nodes)) != 1:
            raise RuntimeError(f"expected 1 function callable node, got {ncallable}")

        return next(iter(nodes))

    def grouped_expression_contents_node(self, group_node, **kwargs):
        nodes = self.in_edge_source_nodes_by_edge_type(
            group_node, KatEdgeType.ARGUMENT, **kwargs
        )

        if (ncallable := len(nodes)) != 1:
            raise RuntimeError(f"expected 1 group contents node, got {ncallable}")

        return next(iter(nodes))

    def expression_operator_node(self, expression_node, **kwargs):
        nodes = self.in_edge_source_nodes_by_edge_type(
            expression_node, KatEdgeType.EXPRESSION_OPERATOR, **kwargs
        )

        if (ncallable := len(nodes)) != 1:
            raise RuntimeError(f"expected 1 expression callable node, got {ncallable}")

        return next(iter(nodes))

    def expression_operand_l_node(self, expression_node, **kwargs):
        nodes = self.in_edge_source_nodes_by_edge_type(
            expression_node, KatEdgeType.ARGUMENT, **kwargs
        )

        if (ncallable := len(nodes)) != 1:
            raise RuntimeError(
                f"expected 1 expression left operand node, got {ncallable}"
            )

        return next(iter(nodes))

    def expression_operand_r_node(self, expression_node, **kwargs):
        nodes = self.in_edge_source_nodes_by_edge_type(
            expression_node, KatEdgeType.ARGUMENT, **kwargs
        )

        if (ncallable := len(nodes)) != 1:
            raise RuntimeError(
                f"expected 1 expression right operand node, got {ncallable}"
            )

        return next(iter(nodes))

    def array_item_nodes(self, array_node, **kwargs):
        return self.in_edge_source_nodes_by_edge_type(
            array_node, KatEdgeType.ARGUMENT, **kwargs
        )

    def _inclusive_descendants(self, node):
        """The descendant nodes of `node`, including `node` if it is part of a cycle.

        This is a modified version of
        :func:`networkx.algorithms.shortest_paths.unweighted.single_source_shortest_path_length`.
        """
        seen = set()
        nextlevel = set(self.adj[node])
        n = len(self.adj)
        while nextlevel:
            thislevel = nextlevel
            nextlevel = set()
            found = []
            for v in thislevel:
                if v not in seen:
                    seen.add(v)
                    found.append(v)
                    yield v
            if len(seen) == n:
                return
            for v in found:
                nextlevel.update(self.adj[v])
        del seen

    @classmethod
    def statement_node_name(cls, statement, adapter, parent_path=None):
        if adapter.singular:
            path = statement.directive.value
        else:
            if adapter.named:
                path = statement.name.value
            else:
                # This is a directive that can be specified multiple times, but has no name (e.g.
                # `link`). This means we can't use the name as a unique node name. Append the line
                # number instead.
                path = f"{statement.directive.value}__{statement.directive.lineno}"

        if parent_path is not None:
            path = f"{parent_path}.{path}"

        return path

    @classmethod
    def item_node_name(cls, name, parent_path):
        return f"{parent_path}.{name}"

    @classmethod
    def function_operator_node_name(cls, operator, parent_path):
        return f"{parent_path}.func#{operator.display_value}"

    @classmethod
    def path_branch_base(cls, path):
        """The base node name of `path`'s branch."""
        assert path.startswith(cls.ROOT_NODE_NAME), f"{path} is invalid"
        return ".".join(path.split(".")[:3])

    def parameter_target_root_element_path(self, target):
        # Grab the element name.
        target_owner = target.split(".")[0]

        for path, data in self.root_directive_nodes(data=True):
            if "name_token" not in data:
                # Not an element.
                continue
            if data["name_token"].value == target_owner:
                return path

        raise ValueError(f"target '{target}' not found")
