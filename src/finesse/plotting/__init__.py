"""
Plotting tools for Finesse, providing convenient style templates for
:mod:`matplotlib.pyplot` and functions for quick visualisation of detector
and/or probe outputs.
"""

from .graph import graphviz_draw, plot_graph, plot_graphviz, plot_nx_graph
from .plot import (
    Plotter,
    bode,
    plot_field,
    rescale_axes_SI_units,
    plot_2d_data,
    plot_2d_complex_data,
)
from .style import context, list_styles, use
from .tools import init

__all__ = (
    # from .graph
    "graphviz_draw",
    "plot_graph",
    "plot_graphviz",
    "plot_nx_graph",
    # from .plot
    "Plotter",
    "bode",
    "plot_field",
    "rescale_axes_SI_units",
    "plot_2d_data",
    "plot_2d_complex_data",
    # from .style
    "context",
    "list_styles",
    "use",
    # from .tools
    "init",
)
