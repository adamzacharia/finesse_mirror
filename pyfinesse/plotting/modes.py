import matplotlib as mpl
import numpy as np

class Default:
    @classmethod
    def apply(cls):
        fig_width_pt = 469.755
        inches_per_pt = 1.0/72.27
        golden_ratio = (np.sqrt(5.0) - 1.0)/2.0
        mpl.rcParams.update({
            "font.family" : "serif",
            "font.serif" : ["Latin Modern"],
            "font.size" : 9,
            "text.usetex" : True,
            "axes.prop_cycle" : mpl.cycler('color', ['b', 'r', 'k', 'g', 'c', 'm', 'y']),
            "figure.figsize" : [fig_width_pt*inches_per_pt,
                                fig_width_pt*inches_per_pt*golden_ratio],
            "figure.dpi" : 96,
            "savefig.dpi" : 300,
            "savefig.bbox" : 'tight',
            "savefig.transparent" : True,
            "pdf.compression" : 9,
            "axes.formatter.useoffset" : False,
            "axes.formatter.use_locale" : False,
            "grid.linewidth" : 0.25,
            "grid.linestyle" : ":",
            "grid.color" : (0.6, 0.6, 0.6, 1),
            "figure.titlesize" : 12
        })
