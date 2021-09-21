import logging
from .style import use
import networkx as nx
from finesse.utilities.graph import remove_orphans

LOGGER = logging.getLogger(__name__)

DEFAULT_FORMATS = ("svg",)

def _in_ipython():
    """Checks whether the current script is running under IPython.

    Returns
    -------
    bool
        True if __IPYTHON__ is defined, otherwise False.
    """
    try:
        __IPYTHON__
    except NameError:
        return False
    else:
        return True


def init(mode="display", dpi=None, fmts=None):
    """Sets up default plotting parameters for a desired display mode.

    Parameters
    ----------
    mode : str
        Display mode to use, either 'display' or 'paper'.

    dpi : int, optional
        DPI (Dots per inch) to display and save figures with. Defaults to
        current setting.

    fmts : list of str, optional
        List of image formats to allow for display when running under IPython; defaults to
        :data:`.DEFAULT_FORMATS`.
    """
    import matplotlib as mpl

    if fmts is None:
        fmts = DEFAULT_FORMATS

    if _in_ipython():
        try:
            from IPython.display import set_matplotlib_formats

            ipy = get_ipython()
            try:
                ipy.magic("matplotlib inline")
            except KeyError:
                try:
                    ipy.magic("matplotlib qt")
                except KeyError:
                    LOGGER.warning(
                        "Could not set matplotlib backend. Tried inline and Qt."
                    )
            finally:
                set_matplotlib_formats(*fmts)
        except NameError:
            pass

    # TODO (sjr) handle plotting options in user config

    if mode == "display":
        use(["default"])
    elif mode == "paper":
        if not _in_ipython():
            mpl.use("pgf")
        use(["default", "paper"])
    else:
        raise (BaseException("Plotting mode must be either 'display' or 'paper'."))

    if dpi is not None:
        dpi = int(dpi)
        mpl.rcParams.update({"figure.dpi": dpi})
        mpl.rcParams.update({"savefig.dpi": dpi})
    # always apply white background and remove transparency. Make plots readable
    # when using dark background/themes in jupyter notebooks and such
    mpl.rcParams.update(
        {"figure.facecolor": (1.0, 1.0, 1.0, 1.0),}  # red   with alpha = 30%
    )


def add_colorbar(im, **kwargs):
    """Adds a vertical color bar to an image plot.

    Parameters
    ----------
    im : :class:`matplotlib.image.AxesImage`

      An image plot, e.g. return value of a call to ``plt.imshow()``.

    Returns
    -------
    Handle to the colorbar.
    """
    ## Credit to: https://joseph-long.com/writing/colorbars/
    from mpl_toolkits.axes_grid1 import make_axes_locatable
    import matplotlib.pyplot as plt

    last_axes = plt.gca()
    ax = im.axes
    fig = ax.figure
    divider = make_axes_locatable(ax)
    cax = divider.append_axes("right", size="5%", pad=0.05)
    cbar = fig.colorbar(im, cax=cax, **kwargs)
    plt.sca(last_axes)
    return cbar

def graphviz_draw(model, draw_labels=True, angle=0, overlap=True, ratio=0.45, edge_len=1.0, size=(13, 7), format='svg'):
    """Draws a |graphviz| figure using |neato| layout.
    The default settings are tested to produce a passable drawing of the 
    aLIGO DRMI graph.

    The angle parameter rotates the graph by |angle| degrees relative to the 
    first edge in the graph, which most of the time is the edge coming out 
    of the laser. Set |angle=False| to disable rotation and let graphviz
    decide how to rotate the graph.

    The svg format sometimes crops the image too hard, which results in clipped
    nodes or edges, if that happens increase the |pad| graph_attr or use the
    |png| format.
    
    Example
    kat = finesse.ligo.make_aligo()
    finesse.plotting.tools.graphviz_draw(model)
    """

    G = remove_orphans(model.optical_network, inplace=False)
    A = nx.drawing.nx_agraph.to_agraph(G)
    
    # remove unnecessary metadata from DOT file
    for node in A.nodes():
        for k in node.attr.keys():
            node.attr[k] = ''
    for edge in A.edges():
        for k in edge.attr.keys():
            edge.attr[k] = ''
            
    A.graph_attr['mode'] = 'sgd'
    A.graph_attr['maxiter'] = 500
    A.graph_attr['size'] = f'{size[0]},{size[1]}'
    A.graph_attr['pad'] = 0.1
    A.graph_attr['normalize'] = angle
    A.edge_attr['len'] = edge_len
            
    if draw_labels:
        A.node_attr['shape'] = 'oval'
        A.graph_attr['overlap'] = overlap
        A.graph_attr['ratio'] = ratio
    else:
        A.node_attr['shape'] = 'circle'
        A.node_attr['style'] = 'filled'
        A.node_attr['label'] = ' '

    if format == 'svg':
        byt = A.draw(format=format, prog='neato')
    elif format == 'png':
        byt = A.draw(format=format, prog='neato')
    else:
        raise ValueError(f'unknown {format=}')

    if _in_ipython():
        from IPython.display import Image, SVG
        if format == 'svg':
            out = SVG(byt)
        elif format in ['png']:
            out = Image(byt)
    else:
        out = None
    # TODO add write to file
    return out
