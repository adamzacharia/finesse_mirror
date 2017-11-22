import matplotlib as mpl

class Default:
    @classmethod
    def apply(cls):
        mpl.rcParams.update({
            "font.family" : "serif",
            "font.serif" : ["Computer Modern"],
            "font.size" : 9
        })
