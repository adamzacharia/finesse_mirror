"""
Containers for paths traversed through a configuration.
"""

from functools import reduce
import networkx as nx
from finesse.components import Space


class OpticalPath(object):
    """Represents a path traversing through optical connections of a :class:`.Model` instance.

    The underlying data stored by instances of this class are lists of two-element tuples containing
    optical nodes and the components that they connect into. This list is formatted as `[(from_node,
    to_comp)]` where `from_node` is an :class:`.OpticalNode` instance and `to_comp` can be any
    sub-class instance of :class:`.Connector`; `from_node` is then an input node to `to_comp`.

    A handle to the underlying list can be obtained through accessing the property
    :attr:`OpticalPath.data`. This is not required for iterating through the path entries however,
    as this class provides iterator access itself.

    Parameters
    ----------
    path : list
        A list of 2-tuples containing the path data; first element stores the :class:`.OpticalNode`,
        second element stores the component this node feeds into.
    """

    def __init__(self, path):
        self.__path = path

    def __str__(self):
        from tabulate import tabulate

        return tabulate(
            self.__path,
            ["From optical node", "Into component"],
            tablefmt="fancy_grid",
            missingval="None",
        )

    def __iter__(self):
        return iter(self.__path)

    def __next__(self):
        return next(self.__path)

    @property
    def data(self):
        """A handle to the underlying path data.

        :getter: Returns the list of 2-tuples containing the path data.
        """
        return self.__path

    @property
    def nodes_only(self):
        """The path data with only the :class:`.OpticalNode` sequence.

        :getter: Returns a list of the sequence of traversed optical nodes.
        """
        return [pair[0] for pair in self.__path]

    @property
    def components_only(self):
        """The path data with only the component sequence.

        :getter: Returns a list of the sequence of traversed components.
        """
        return [pair[1] for pair in self.__path if pair[1] is not None]

    @property
    def spaces(self):
        """The spaces in the optical path.

        :getter: Yields the spaces in the optical path.
        """
        for _, to_comp in self.__path:
            if isinstance(to_comp, Space):
                yield to_comp

    @property
    def length(self):
        """The length of the optical path.

        This returns the optical path length, i.e. the geometric length of each space scaled by its
        refractive index.

        :getter: Returns the total traversed length of the optical path (in metres).
        """
        return sum([space.L / space.nr for space in self.spaces])


class Tree:
    """A graph that can be represented as a tree.

    Parameters
    ----------
    graph : :class:`nx.DiGraph`
        The directed graph that is to be represented as a tree.
    root : str
        The name of the node to use as the root of the tree.
    """

    def __init__(self, graph, root):
        tree = nx.dfs_tree(graph, root)

        if not nx.is_forest(tree) or not nx.is_directed(tree):
            raise ValueError("Graph must be a forest (no undirected cycles).")

        self.__graph = graph
        self.__root = root
        self.__tree = tree

    def draw_tree(self, coupling_types=None):
        """Draw the tree in textual form.

        Based on https://stackoverflow.com/a/49638425/2251982.

        Parameters
        ----------
        coupling_types : sequence of int, optional
            Edge coupling types of type :class:`~finesse.components.general.CouplingType` to
            include. Defaults to all.

        Returns
        -------
        str
            The tree in textual form.
        """
        branch = "├─"
        pipe = "│"
        end = "└─"
        dash = "─"

        lines = []

        def _draw_tree_nx(parent, node, level, last=False, sup=[]):
            def _filter_coupling_type(parent, node):
                if parent is None:
                    return True
                edge = self.__graph.edges[(parent, node)]
                if (
                    coupling_types is not None
                    and edge["coupling_type"] not in coupling_types
                ):
                    return False
                return True

            def update(left, i):
                if i < len(left):
                    left[i] = "   "
                return left

            initial = [f"{pipe}  "] * level
            parts = reduce(update, sup, initial)
            prefix = "".join(parts)

            if parent is not None:
                edge = self.__graph.edges[(parent, node)]
                in_port_name = edge["in_ref"]().port.full_name
                out_port_name = edge["out_ref"]().port.full_name
                connection_info = f"{in_port_name} -> {out_port_name}"
            else:
                connection_info = None

            suffix = f"{dash} {node}"
            if connection_info is not None:
                suffix = f"{suffix} ({connection_info})"

            if last:
                line = prefix + end + suffix
            else:
                line = prefix + branch + suffix
            lines.append(line)

            children = list(
                filter(
                    lambda successor: _filter_coupling_type(node, successor),
                    self.__tree.successors(node),
                )
            )

            if children:
                level += 1
                for child in children[:-1]:
                    _draw_tree_nx(node, child, level, sup=sup)
                _draw_tree_nx(node, children[-1], level, last=True, sup=[level] + sup)

        source_nodes = [n for n in self.__tree.nodes if self.__tree.in_degree[n] == 0]

        if source_nodes:
            level = 0
            for node in source_nodes[:-1]:
                _draw_tree_nx(None, node, level, last=False, sup=[])
            _draw_tree_nx(None, source_nodes[-1], level, last=True, sup=[0])

        return "\n".join(lines)

    def __str__(self):
        return self.draw_tree()
