import matplotlib as mpl
import numpy as np

inches_per_pt = 1.0/72.27
golden_ratio = (np.sqrt(5.0) - 1.0)/2.0
latex_fig_width_pt = 469.755
nbook_fig_width_pt = 858.20625*golden_ratio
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
            "figure.figsize" : [latex_fig_width_pt*inches_per_pt,
                                latex_fig_width_pt*inches_per_pt*golden_ratio],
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
            "figure.figsize" : [nbook_fig_width_pt*inches_per_pt,
                                nbook_fig_width_pt*inches_per_pt*golden_ratio],
            })

class Paper:
    @classmethod
    def apply(cls):
        Default.apply()
