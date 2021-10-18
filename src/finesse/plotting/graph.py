"""Graph plotting."""

from collections import defaultdict
import matplotlib.pyplot as plt
import networkx as nx
import numpy as np
from ..utilities import graph_layouts, option_list
from ..utilities.graph import remove_orphans, copy_graph, default_key
from .tools import _in_ipython


def plot_graph(
    network, layout, graphviz=False, **kwargs,
):
    from ..environment import has_pygraphviz

    if graphviz and not has_pygraphviz():
        raise ModuleNotFoundError(
            "The graphviz option requires pygraphviz and graphviz to be installed"
        )

    plotter = plot_graphviz if graphviz else plot_nx_graph
    plotter(network, layout, **kwargs)


def plot_nx_graph(
    network,
    layout,
    node_labels=True,
    node_attrs=False,
    edge_attrs=False,
    node_color_key=None,
    edge_color_key=None,
    label_font_size=12,
    attr_font_size=6,
    edge_font_size=6,
    **kwargs,
):
    """Plot graph with NetworkX.

    Parameters
    ----------
    network : :class:`networkx.Graph`
        The network to plot.

    layout : str
        The layout type to use. Any layout algorithm provided by
        :mod:`networkx.drawing.layout` is supported.

    node_labels : :class:`bool`, optional
        Show node names; defaults to True.

    node_attrs : :class:`bool` or :class:`list`, optional
        Show node data. This can be `True`, in which case all node data is shown, or a
        list, in which case only the specified keys are shown. Defaults to `True`.

    edge_attrs : :class:`bool` or :class:`list`, optional
        Show edge data. This can be `True`, in which case all edge data is shown, or a
        list, in which case only the specified keys are shown. Defaults to `True`.

    node_color_key : callable, optional
        Key function accepting a node and its attribute :class:`dict` and returning a
        group. Each group is assigned a unique color. If not specified, nodes are not
        colored.

    edge_color_key : callable, optional
        Key function accepting an edge (u, v) and its attribute :class:`dict` and
        returning a group. Each group is assigned a unique color. If not specified,
        edges are not colored.

    label_font_size, attr_font_size, edge_font_size : :class:`int`, optional
        Font size for node labels, attributes and edges. Defaults to 12, 6 and 6,
        respectively.

    Other Parameters
    ----------------
    kwargs
        Anything else supported by :func:`networkx.drawing.nx_pylab.draw`.

    Raises
    ------
    ValueError
        If the specified layout is not supported.

    Exception
        If the graph cannot be represented with the specified layout.
    """
    from ..utilities import stringify

    if node_color_key is not None:
        if "node_color" in kwargs:
            raise ValueError(
                "cannot specify both 'node_color' and 'node_color_key' arguments"
            )

        # Assign node colors.
        cycler = iter(plt.rcParams["axes.prop_cycle"].by_key()["color"])
        group_colors = defaultdict(lambda: next(cycler))
        kwargs["node_color"] = [
            group_colors[node_color_key(node, data)]
            for node, data in network.nodes(data=True)
        ]

    if edge_color_key is not None:
        if "edge_color" in kwargs:
            raise ValueError(
                "cannot specify both 'edge_color' and 'edge_color_key' arguments"
            )

        # Assign edge colors.
        cycler = iter(plt.rcParams["axes.prop_cycle"].by_key()["color"])
        group_colors = defaultdict(lambda: next(cycler))
        kwargs["edge_color"] = [
            group_colors[edge_color_key((u, v), data)]
            for u, v, data in network.edges(data=True)
        ]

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

    nx.draw(
        network,
        pos,
        with_labels=node_labels,
        verticalalignment="bottom",
        font_size=label_font_size,
        **kwargs,
    )

    if node_attrs:
        data = network.nodes(data=True)

        if node_attrs is not True:  # Needs to be like this!
            # Show only certain data.
            data = [
                (
                    node,
                    {
                        key: value
                        for key, value in node_data.items()
                        if key in node_attrs
                    },
                )
                for node, node_data in data
            ]

        node_labels = {
            node: "\n".join(
                [f"{key}={stringify(value)}" for key, value in node_attrs.items()]
            )
            for node, node_attrs in data
        }
        nx.draw_networkx_labels(
            network,
            pos,
            labels=node_labels,
            verticalalignment="top",
            font_size=attr_font_size,
        )

    if edge_attrs:
        data = network.edges(data=True)

        if edge_attrs is not True:  # Needs to be like this!
            # Show only certain data.
            data = (
                (
                    u,
                    v,
                    {
                        key: value
                        for key, value in edge_data.items()
                        if key in edge_attrs
                    },
                )
                for u, v, edge_data in data
            )

        edge_labels = {
            (u, v): "\n".join(
                [f"{key}={stringify(value)}" for key, value in edge_attrs.items()]
            )
            for u, v, edge_attrs in data
        }
        nx.draw_networkx_edge_labels(
            network, pos, edge_labels=edge_labels, font_size=edge_font_size,
        )

    plt.show()


def plot_graphviz(network, layout):
    """Plot graph with graphviz.

    The `pygraphviz` Python package must be installed and available on the current
    Python path, and `graphviz` must be available on the system path.

    Parameters
    ----------
    network : :class:`networkx.Graph`
        The network to plot.

    layout : str
        The layout type to use. Any layout algorithm provided by graphviz is supported.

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

def graphviz_draw(model=None, network=None, draw_orphans=False, draw_labels=True, angle=0, overlap=True, scale=1.0, ratio=None, size=(13, 7), pad=(1.0, 1.0), format='svg', layout='neato', ipython_display=True, graph_attrs=dict(), node_attrs=dict(), edge_attrs=dict(), out_keys=None, **kwargs):
    """This should get merged with plot_graphviz at some point.
    
    Draws a |graphviz| figure using |neato| layout.
    The default settings are tested to produce a passable drawing of the 
    aLIGO DRMI graph.

    Parameters
    ----------
    angle : float or bool
        The angle parameter rotates the graph by |angle| degrees relative to the 
        first edge in the graph, which most of the time is the edge coming out 
        of the laser. Set |angle=False| to disable rotation and let graphviz
        decide how to rotate the graph.

    overlap : bool or str
        Setting for how graphviz deals with node overlaps. Set to False for
        graphviz to attempt to remove overlaps. Note that overlap removal runs as 
        a post-processing step after initial layout and usually makes the graph look
        worse.

    ratio : float
        Post processing step to stretch the graph. Used for stretching horizontally
        to compoensate for wider nodes to fit node labels.

    The svg format sometimes crops the image too hard, which results in clipped
    nodes or edges, if that happens increase the |pad| graph_attr or use the
    |png| format.

    The |scale| graphviz parameter only seems to work for neato layouts.
    The |ratio| graphviz parameter seems to override any manual edge positioning.
    Instead we manually calculate new positions based on |scale| and |ratio|.
    
    Example
    ----------
    import finesse.ligo
    import finesse.plotting
    kat = finesse.ligo.make_aligo()
    finesse.plotting.graph.graphviz_draw(kat)
    """
    from ..environment import has_pygraphviz

    if not has_pygraphviz():
        raise ModuleNotFoundError(
            "Requires pygraphviz and graphviz to be installed"
        )

    if network is None:
        network = model.optical_network
    
    if not draw_orphans:
        G = remove_orphans(network, inplace=False)
    else:
        G = copy_graph(network)
    A = nx.drawing.nx_agraph.to_agraph(G)
    
    # remove unnecessary metadata from DOT file
    for node in A.nodes():
        for k in node.attr.keys():
            node.attr.clear()
    for edge in A.edges():
        for k in edge.attr.keys():
            edge.attr.clear()
            
    A.graph_attr['mode'] = kwargs.pop('mode', 'sgd')
    A.graph_attr['maxiter'] = kwargs.pop('maxiter', 300)
    A.graph_attr['size'] = f'{size[0]},{size[1]}'
    A.graph_attr['pad'] = f'{pad[0]},{pad[1]}'
    A.graph_attr['normalize'] = angle
    A.graph_attr['overlap'] = overlap

    # the first attributes applied propagate to the rest of the nodes/edges
    A.node_attr.update(**node_attrs)
    A.edge_attr.update(**edge_attrs)

    A.node_attr['style'] = kwargs.pop('style', 'filled')
            
    if draw_labels:
        if ratio is None: ratio = 1.4
        for n in A.nodes():
            n.attr['shape'] = default_key(kwargs, 'shape', 'oval')
            n.attr['style'] = default_key(kwargs, 'style', 'filled')
    else:
        if ratio is None: ratio = 1.0
        A.node_attr['shape'] = kwargs.pop('shape', 'circle')
        A.node_attr['label'] = kwargs.pop('label', ' ')

    # apply remaining graphviz attributes (overides already existing ones)
    A.graph_attr.update(**graph_attrs)

    if layout is not None:
        A.layout(layout) # DOT file now has node and edge positions

        # hack for scale attribute not working in fdp and sfdp layouts
        # https://gitlab.com/graphviz/graphviz/-/issues/2129
        for n in A.nodes():
            new_pos = np.array(n.attr['pos'].split(','), dtype=float) * scale
            new_pos[0] *= np.sqrt(ratio)
            new_pos[1] /= np.sqrt(ratio)
            n.attr['pos'] = f'{new_pos[0]},{new_pos[1]}'
        for e in A.edges():
            # remove existing edge position to force them to be automatic
            e.attr.pop('pos')

        # manually force node attributes
        for n in A.nodes():
            if (_ := default_key(kwargs, 'node_margin', None)) is not None:
                n.attr['margin'] = _
            if (_ := default_key(kwargs, 'node_width', None)) is not None:
                n.attr['width'] = _
            if (_ := default_key(kwargs, 'node_height', None)) is not None:
                n.attr['height'] = _

        byt = A.draw(format=format)

        if ipython_display:
            from IPython.display import Image, SVG
            if format == 'svg':
                disp = SVG(byt)
            elif format in ['png', 'bmp', 'jpg', 'jpeg']:
                disp = Image(byt)
            else:
                raise ValueError(f'unknown {format=}')
            out = disp
        else:
            out = byt
        # TODO add option to write to file

    if out_keys is not None:
        out_dict = {}
        for key in out_keys:
            out_dict[key] = locals().pop(key, None)
        out = out_dict
    
    return out