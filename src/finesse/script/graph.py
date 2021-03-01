# Can remove once Finesse requires at least Python 3.9.
from __future__ import annotations

from enum import auto, Flag
import networkx as nx


class KatNodeType(Flag):
    ROOT = auto()

    # Containers.
    ELEMENT = auto()
    FUNCTION = auto()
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
        graph = self.subgraph(self.root_directive_nodes()).copy()

        # Reassign parameter dependencies so the source is from the owning element.
        for target_directive, source_argument, data in self.edges(data=True):
            if data["type"] != KatEdgeType.PARAMETER_DEPENDENCY:
                continue

            source_directive = self.path_branch_base(source_argument)
            graph.add_edge(target_directive, source_directive, **data)

        return graph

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

    def out_edge_target_nodes_by_edge_type(self, node, edge_types, **kwargs):
        edges = self.out_edges_by_edge_type(node, edge_types)
        return self._node_view([edge[1] for edge in edges], **kwargs)

    def root_argument_edges(self, **kwargs):
        return self.in_edges_by_edge_type(
            self.ROOT_NODE_NAME, KatEdgeType.ARGUMENT, **kwargs
        )

    def directive_nodes(self, **kwargs):
        """All directive nodes."""
        return self.nodes_by_node_type(KatNodeType.DIRECTIVE_NODES, **kwargs)

    def root_directive_nodes(self, **kwargs):
        # Return nodes that are a DIRECTIVE_NODES type but don't have outgoing edges
        # (dependencies) of type ARGUMENT which would indicate they are not a root directive.
        return self.in_edge_source_nodes_by_edge_type(
            self.ROOT_NODE_NAME, KatEdgeType.ARGUMENT, **kwargs
        )

    def dependent_argument_nodes(self, node, **kwargs):
        return self.in_edge_source_nodes_by_edge_type(
            node, KatEdgeType.ARGUMENT, **kwargs
        )

    def argument_node_order(self, node):
        edges = self.out_edges_by_edge_type(node, KatEdgeType.ARGUMENT, data="order")
        if (nedges := len(edges)) != 1:
            raise RuntimeError(f"expected 1 argument edge, got {nedges}")
        _, __, order = next(iter(edges))
        return order

    def is_independent(self, node):
        """Check if the node has no external dependencies.

        A node is independent if it is a terminal type or if it or its arguments have no
        non-argument incoming edges.
        """
        if dependencies := self.dependent_argument_nodes(node):
            return all(self.is_independent(dep) for dep in dependencies)
        node_type = self.nodes[node]["type"]
        if node_type not in KatNodeType.COMPILER_TERMINAL_NODES or self.in_edges(node):
            return False
        return True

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
    def path_branch_base(cls, path, reference=ROOT_NODE_NAME):
        """The base node name of `path`'s branch."""
        prefix = f"{reference}."

        assert path.startswith(prefix), f"{path} must start with {prefix}"
        path = path[len(prefix) :]
        return f"{prefix}{path.split('.')[0]}"

    def param_target_element_path(self, target):
        """The owning element path for `target`.

        Target should be in the form "element_name{.param_name{.param_name {...}}}.
        """
        # Grab the target's element name.
        pieces = target.split(".")
        assert len(pieces) >= 1, f"{target} is an invalid param path"
        owner = pieces[0]

        for path, name_token in self.root_directive_nodes(data="name_token"):
            if not name_token:
                # Not an element.
                continue
            if name_token.value == owner:
                return path

        raise ValueError(f"target '{target}' not found")
