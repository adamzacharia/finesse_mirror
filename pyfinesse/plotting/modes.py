import matplotlib as mpl
import numpy as np

INCHES_PER_PT = 1.0/72.27
GOLDEN_RATIO = (np.sqrt(5.0) - 1.0)/2.0
LATEX_FIG_WIDTH_PT = 469.755
NBOOK_FIG_WIDTH_PT = 858.20625*GOLDEN_RATIO
class Default:
    @classmethod
    def apply(cls):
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
            "figure.figsize" : [LATEX_FIG_WIDTH_PT*INCHES_PER_PT,
                                LATEX_FIG_WIDTH_PT*INCHES_PER_PT*GOLDEN_RATIO],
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
        mpl.rcParams.update({
            "figure.figsize" : [NBOOK_FIG_WIDTH_PT*INCHES_PER_PT,
                                NBOOK_FIG_WIDTH_PT*INCHES_PER_PT*GOLDEN_RATIO],
            })

class Paper:
    @classmethod
    def apply(cls):
        Default.apply()

def apply_default():
    fig_width = LATEX_FIG_WIDTH_PT*INCHES_PER_PT
    fig_height = fig_width*GOLDEN_RATIO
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
    apply_default()
    fig_width = NBOOK_FIG_WIDTH_PT*INCHES_PER_PT
    fig_height = fig_width*GOLDEN_RATIO
    mpl.rcParams.update({
        "figure.figsize" : [fig_width, fig_height]
    })

def apply_paper(split_columns=False):
    apply_default()
    if split_columns:
        fig_width = 0.5*LATEX_FIG_WIDTH_PT*INCHES_PER_PT
        fig_height = fig_width*GOLDEN_RATIO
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
