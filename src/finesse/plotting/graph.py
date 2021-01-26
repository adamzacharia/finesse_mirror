"""Graph plotting."""

from pprint import pformat
import matplotlib.pyplot as plt
import networkx as nx
from ..utilities import graph_layouts, option_list


def plot_nx_graph(
    network, layout="planar", labels=True, node_data=True, edge_data=True
):
    """Plot graph with NetworkX.

    Parameters
    ----------
    network : :class:`nx.Graph`
        The network to plot.

    layout : str, optional
        The layout type to use. Any layout algorithm provided by :mod:`nx.drawing.layout` is
        supported. Defaults to "spring".

    labels : :py:class:`bool`, optional
        Show node names; defaults to True.

    node_data : :py:class:`bool`, optional
        Show node data; defaults to True.

    edge_data : :py:class:`bool`, optional
        Show edge data; defaults to True.

    Raises
    ------
    ValueError
        If the specified layout is not supported.

    Exception
        If the graph cannot be represented with the specified layout.
    """
    layouts = graph_layouts()

    try:
        posfunc = layouts[layout.casefold()]
    except KeyError:
        choices = option_list(layouts)

        raise ValueError(
            f"Layout '{layout}' is not available in NetworkX (choose from {choices})."
        )

    try:
        pos = posfunc(network)
    except nx.NetworkXException as e:
        if "G is not planar" in str(e):
            raise Exception(
                "Graph cannot be represented with a planar layout. Try a different layout."
            ) from e

    nx.draw(network, pos, with_labels=labels, verticalalignment="bottom")

    if node_data:
        node_labels = {node: pformat(data) for node, data in network.nodes(data=True)}
        nx.draw_networkx_labels(
            network, pos, labels=node_labels, verticalalignment="top", font_size=6,
        )

    if edge_data:
        edge_labels = {(u, v): pformat(data) for u, v, data in network.edges(data=True)}
        nx.draw_networkx_edge_labels(
            network, pos, edge_labels=edge_labels, font_size=6,
        )

    plt.show()


def plot_graphviz(network, layout="neato"):
    """Plot graph with graphviz.

    The `pygraphviz` Python package must be installed and available on the current Python path, and
    `graphviz` must be available on the system path.

    Parameters
    ----------
    network : :class:`nx.Graph`
        The network to plot.

    layout : str, optional
        The layout type to use. Any layout algorithm provided by graphviz is supported. Defaults to
        "neato".

    Raises
    ------
    ValueError
        If the specified layout is not supported.

    ImportError
        If graphviz or pygraphviz is not installed.
    """
    from networkx.drawing.nx_agraph import view_pygraphviz

    layouts = ("neato", "dot", "fdp", "sfdp", "circo")
    gvlayout = layout.casefold()

    if gvlayout not in layouts:
        choices = option_list(layouts)

        raise ValueError(
            f"Layout '{layout}' is not available in graphviz (choose from {choices})."
        )

    view_pygraphviz(network, prog=gvlayout)
