import matplotlib as mpl
import numpy as np

class Params:
    INCHES_PER_PT = 1.0/72.27
    GOLDEN_RATIO = (np.sqrt(5.0) - 1.0)/2.0
    LATEX_FIG_WIDTH_PT = 469.755
    NBOOK_FIG_WIDTH_PT = 858.20625*GOLDEN_RATIO

class Default:
    @classmethod
    def apply(cls):
        fig_width = Params.LATEX_FIG_WIDTH_PT*Params.INCHES_PER_PT
        fig_height = fig_width*Params.GOLDEN_RATIO
        mpl.rcParams.update({
            "font.family" : "serif",
            "font.serif" : ["Latin Modern"],
            "font.size" : 9,
            "text.usetex" : True,
            "axes.prop_cycle" : mpl.cycler("color", ["xkcd:blue",
                                                     "xkcd:red",
                                                     "xkcd:black",
                                                     "xkcd:green",
                                                     "xkcd:orange",
                                                     "xkcd:fuchsia"]),
            "figure.figsize" : [fig_width, fig_height],
            "figure.dpi" : 96,
            "savefig.dpi" : 300,
            "savefig.bbox" : "tight",
            "savefig.transparent" : True,
            "pdf.compression" : 9,
            "axes.formatter.useoffset" : False,
            "axes.formatter.use_locale" : False,
            "grid.linewidth" : 0.25,
            "grid.linestyle" : ":",
            "grid.color" : (0.6, 0.6, 0.6, 1),
            "figure.titlesize" : 12
        })

class Notebook:
    @classmethod
    def apply(cls):
        Default.apply()
        fig_width = Params.NBOOK_FIG_WIDTH_PT*Params.INCHES_PER_PT
        fig_height = fig_width*Params.GOLDEN_RATIO
        mpl.rcParams.update({
            "figure.figsize" : [fig_width, fig_height]
        })

class Paper:
    @classmethod
    def apply(cls):
        Default.apply()

def apply_default():
    """Applies default pykat plotting properties to `matplotlib.rcParams`."""
    fig_width = Params.LATEX_FIG_WIDTH_PT*Params.INCHES_PER_PT
    fig_height = fig_width*Params.GOLDEN_RATIO
    mpl.rcParams.update({
        "font.family" : "serif",
        "font.serif" : ["Latin Modern"],
        "font.size" : 9,
        "text.usetex" : True,
        "axes.prop_cycle" : mpl.cycler("color", ["xkcd:blue",
                                                 "xkcd:red",
                                                 "xkcd:black",
                                                 "xkcd:green",
                                                 "xkcd:orange",
                                                 "xkcd:fuchsia"]),
        "figure.figsize" : [fig_width, fig_height],
        "figure.dpi" : 96,
        "savefig.dpi" : 300,
        "savefig.bbox" : "tight",
        "savefig.transparent" : True,
        "pdf.compression" : 9,
        "axes.formatter.useoffset" : False,
        "axes.formatter.use_locale" : False,
        "grid.linewidth" : 0.25,
        "grid.linestyle" : ":",
        "grid.color" : (0.6, 0.6, 0.6, 1.0),
        "figure.titlesize" : 12
    })

def apply_notebook():
    """Applies default pykat plotting properties to `matplotlib.rcParams` plus
    modifications for better Jupyter Notebook formatting."""
    apply_default()
    fig_width = Params.NBOOK_FIG_WIDTH_PT*Params.INCHES_PER_PT
    fig_height = fig_width*Params.GOLDEN_RATIO
    mpl.rcParams.update({
        "figure.figsize" : [fig_width, fig_height]
    })

def apply_paper(split_columns=False):
    """Applies default pykat plotting properties to `matplotlib.rcParams` plus
    modifications for better LaTeX paper formatting.

    Parameters
    ----------
    split_columns : `bool`

      Set to `True` if the target LaTeX paper format has two split columns rather
      than a single column.
    """
    apply_default()
    if split_columns:
        fig_width = 0.5*Params.LATEX_FIG_WIDTH_PT*Params.INCHES_PER_PT
        fig_height = fig_width*Params.GOLDEN_RATIO
        mpl.rcParams.update({
            "figure.figsize" : [fig_width, fig_height]
        })

## which one would be nicer to use?

# import pykat
# pykat.plotting.apply_default() # [or apply_default_params() ?]
# ...
# pykat.plotting.apply_paper()

# OR

# import pykat
# pykat.plotting.Default.apply()
# ...
# pykat.plotting.Paper.apply()
