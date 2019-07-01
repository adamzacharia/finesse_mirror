"""
Utility trace tools involving beam traces which do not affect simulation
results.
"""

from collections import OrderedDict

import numpy as np

from finesse.utilities import SI, SI_VALUE, SI_LABEL

class BeamTrace(object):
    """A class for storing and displaying traced beam data from
    a Model. Calling :meth:`.Model.beam_trace_path` produces an
    object of this type, containing the data for the trace performed.
    """
    def __init__(self):
        """Constructs a new, empty instance of `BeamTrace`.

        .. note::
            Construction of a `BeamTrace` instance happens in :meth:`.Model.beam_trace_path`
            where this object is also modified with the trace performed. Initialisation of
            `BeamTrace` objects should not typically happen directly.
        """
        self.data = OrderedDict()
        self.Mabcd = np.matrix([])

    def print(self):
        """Prints a tabular form of the beam trace, showing values for the
        distance traversed, waist-size of the beam, beam radius, RoC, accumulated
        Gouy phase and the beam parameter at each component.
        """
        from tabulate import tabulate
        nodes = self.data["nodes"]
        comps = self.data["components"]

        data = [
            [
                comp.name,
                self.data[comp]['z'],
                self.data[nodes[comps.index(comp)]]['q'].w0/1e-3,
                self.data[nodes[comps.index(comp)]]['q'].w/1e-3,
                self.data[nodes[comps.index(comp)]]['q'].Rc,
                self.data[comp]['gouy'],
                self.data[comp]['qout']
            ] for comp in comps if not self.data[comp]['is_space']
        ]

        first_node = nodes[1] if nodes[0].is_input else nodes[0]

        data.insert(
            0,
            [
                first_node,
                0,
                self.data[first_node]['q'].w0/1e-3,
                self.data[first_node]['q'].w/1e-3,
                self.data[first_node]['q'].Rc,
                0,
                self.data[first_node]['q'],
            ]
        )

        last_space_node = nodes[-2] if nodes[-1].is_input else nodes[-1]

        data.append([
            last_space_node,
            self.data[last_space_node]['z'],
            self.data[last_space_node]['q'].w0/1e-3,
            self.data[last_space_node]['q'].w/1e-3,
            self.data[last_space_node]['q'].Rc,
            self.data[last_space_node]['gouy'],
            self.data[last_space_node]['q'],
        ])

        print(
            tabulate(data,
                ["Name", "z [m]", "w0 [mm]", "Beam radius [mm]", "RoC [m]", "Acc. Gouy [deg]", "q"],
                tablefmt="fancy_grid"
            )
        )


    def plot(self, filename=None, show=True, w_scale=SI.MILLI, markers=None):
        """Plots the beam size and Gouy phase as a function of distance
        along the optical axis which the beam was traced through. The
        positions of components along the traced path are marked on the
        figure.

        Parameters
        ----------
        filename : str, optional
            Optional name of file for saving the figure to.

        show : bool, optional
            Flag determining whether to show the figure, `True` by default.

        w_scale : :class:`.SI`, optional
            Distance scale for beam sizes, `SI.MILLI` by default.

        markers : list, optional
            Optional list of markers to place on the figure.

        Returns
        -------
        fig, axes : :class:`matplotlib.figure.Figure`, tuple of :class:`matplotlib.axis.Axis`
            A tuple of the figure and another tuple containing the two axis handles.
        """
        import matplotlib.pyplot as plt
        data = self.data
        fig = plt.figure()
        ax1 = plt.subplot(211)
        ax2 = plt.subplot(212)
        w_max = 0
        g_max = 0
        gouy = 0
        for comp, from_node in zip(data['components'], data['nodes']):
            gouy = data[comp]['gouy_i']
            gouy_ref = data[comp]['gouy_ref']
            if data[comp]['is_space']:
                L = data[comp]['L']
                q = data[from_node]['q']
                z = data[from_node]['z']
                _z = np.linspace(0, L, 1000)
                g = np.rad2deg(q.gouy(_z+q.z))
                # want to plot accumulated gouy phase so need to use
                # a reference from where it started
                _g = gouy + g - gouy_ref
                w = q.beamsize(_z + q.z)/SI_VALUE[w_scale]
                w_max = max(w_max, w.max())
                g_max = max(g_max, _g.max())
                ax1.plot(z+_z, w)
                ax2.plot(z+_z, _g)
            else:
                z = data[comp]['z']
                ax1.scatter(z, 0, marker='x', color='k')
                ax1.text(z, 0, comp.name+"\n", ha="center", va='bottom', zorder=100)

                ax2.scatter(z, 0, marker='x', color='k')
                ax2.text(z, 0, comp.name+"\n", ha="center", va='bottom', zorder=100)
        if markers is not None:
            for _, z in markers:
                ax1.scatter(z, 0, marker='x', color='r')
                ax1.text(z, 0, _+"\n", ha="center", va='bottom', zorder=100)

                ax2.scatter(z, 0, marker='x', color='r')
                ax2.text(z, 0, _+"\n", ha="center", va='bottom', zorder=100)
        ax1.grid(True, zorder=-10)
        ax1.set_xlim(0, None)
        if w_scale is None:
            ax1.set_ylabel("Beam size [m]")
        else:
            ax1.set_ylabel("Beam size [{}m]".format(SI_LABEL[w_scale]))
        ax1.set_xlabel("Distance [m]")
        ax1.set_ylim(0, w_max)
        ax2.set_xlim(0, None)
        ax2.grid(True, zorder=-10)
        ax2.set_ylabel("Gouy phase [deg]")
        ax2.set_xlabel("Distance [m]")
        ax2.set_ylim(0, g_max)
        plt.tight_layout()
        if filename is not None: plt.savefig(filename)
        if show: plt.show()
        return z + _z, w, _g
