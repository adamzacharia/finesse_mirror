import numpy as np
import pykat

class BeamTrace(object):
    """A class for storing and displaying traced beam data from
    a Model. Can be used in a number of ways:

    Trace construction with a model
        Here ``ifo`` is of type ``finesse.Model`` and ``q_in`` is of
        type ``finesse.optics.gaussian_beams.BeamParam``::

            from finesse.beamtrace import BeamTrace
            trace = BeamTrace(model=ifo, q_in=q_in)
            trace.plot()

        This code snippet would plot the properties of the beam trace
        throughout the entire configuration in ``ifo``.
    
    Calling trace from a model
        Here ``ifo`` is of type ``finesse.Model``, ``q_in`` is of type
        ``finesse.optics.gaussian_beams.BeamParam`` and ``from_node``,
        ``to_node`` are ``finesse.components.Node`` objects::

            ifo.beam_trace(q_in, from_node, to_node).plot()

        This snippet would plot the properties of the beam trace in the
        specified node range of the configuration in ``ifo``.
    """
    def __init__(self, model=None, q_in=None, **kwargs):
        if model is not None and q_in is not None:
            # TODO: replace 'default' with determination of starting and
            # end nodes of whole configuration in model for from_node and
            # to_node, respectively. May not be able to do this however as
            # will not work / not easy to implement for non-linear configurations
            bt = model.beam_trace(
                q_in,
                from_node='default' if 'from_node' not in kwargs\
                    else kwargs['from_node'],
                to_node='default' if 'to_node' not in kwargs\
                    else kwargs['to_node'],
                direction='x' if 'direction' not in kwargs\
                    else kwargs['direction']
            )
            self.data = bt.data
            self.q_in = bt.q_in
            self.q_out = bt.q_out
            self.Mabcd = bt.Mabcd
        elif (model is None and q_in is not None and 'q_out' in 'kwargs'
                and 'Mabcd' in 'kwargs' and 'data' in 'kwargs'):
            # TODO: replace ref-assign with copy-assign
            self.data = kwargs['data']
            self.q_in = q_in
            self.q_out = kwargs['q_out']
            self.Mabcd = kwargs['Mabcd']
    def print(self):
        """Prints a table representation of the beam trace data to
        ``stdout``. This includes the accumulated Gouy phases, beam
        sizes and beam parameters at each traced node.
        """
        from tabulate import tabulate
        comp_w = lambda comp: self.data[self.data['nodes'][self.data['components'].index(comp)][0]]['q'].w/1e-3
        data =  [
                    [
                        _,
                        int(self.data[_]['z']/1e-3),
                        self.data[_]['gouy'],
                        comp_w(_),
                        self.data[_]['qout']
                    ] for _ in self.data['components'] if not self.data[_]['is_space']
                ]
        first_node = self.data['nodes'][0][0]
        data.insert(0,
                        [
                            first_node,
                            0, # firstr point is always 0
                            0, # firstr point is always 0
                            self.data[first_node]['q'].w/1e-3,
                            self.data[first_node]['q']
                        ]   
                    )
        last_node = self.data['nodes'][-1][-1]
        data.append([
                        last_node,
                        int(self.data[last_node]['z']/1e-3),
                        self.data[last_node]['gouy'],
                        self.data[last_node]['q'].w/1e-3,
                        self.data[last_node]['q']
                    ])
        print(tabulate(data,
                       ["Name", "z (mm)", "Acc. Gouy [deg]", "Beam size (mm)", "q"],
                        tablefmt='psql'))

    def plot(self, filename=None, show=True, w_scale="milli", markers=[]):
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
        
        w_scale : str, optional
            Distance scale for beam sizes, `"milli"` by default.

        markers : list, optional
            Optional list of markers to place on the figure.

        Returns
        -------
        A tuple of the figure and a ``np.ndarray`` containing the two axis handles.
        :param filename: Optional name of file for saving the figure to.
        """
        import matplotlib.pyplot as plt
        data = self.data
        fig = plt.figure()
        ax1 = plt.subplot(211)
        ax2 = plt.subplot(212)
        w_max = 0
        g_max = 0
        gouy  = 0
        for comp, (from_node) in zip(data['components'], data['nodes']):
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
                _g = gouy + np.rad2deg(q.gouy(_z + q.z)) - gouy_ref
                w  = q.beamsize(_z + q.z)/pykat.SI[w_scale]
                w_max = max(w_max, w.max())
                g_max = max(g_max, _g.max())
                ax1.plot(z+_z, w, c='r')
                ax2.plot(z+_z, _g, c='r')
            else:
                z = data[comp]['z']
                ax1.scatter(z, 0, marker='x', color='k')
                ax1.text(z, 0, comp.name+"\n", ha="center", va='bottom',zorder=100)
            
                ax2.scatter(z, 0, marker='x', color='k')
                ax2.text(z, 0, comp.name+"\n", ha="center", va='bottom',zorder=100)
        for _, z in markers:
            ax1.scatter(z, 0, marker='x', color='r')
            ax1.text(z, 0, _+"\n", ha="center", va='bottom',zorder=100)
    
            ax2.scatter(z, 0, marker='x', color='r')
            ax2.text(z, 0, _+"\n", ha="center", va='bottom',zorder=100)
        ax1.grid(True, zorder=-10)
        ax1.set_xlim(0, None)
        if w_scale is None:
            ax1.set_ylabel("Beam size [m]")
        else:
            ax1.set_ylabel("Beam size [%sm]"%pykat.SIlabel[w_scale])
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
        return fig, np.array([ax1, ax2])

        @staticmethod
        def trace(model, q_in, from_node, to_node, direction='x'):
            """Returns the trace of a beam in the given model in a
            specified node range.

            Parameters
            ----------
            q_in : `pykat.optics.gaussian_beams.BeamParam`

                Input beam parameter.
            
            from_node : `str`

                Node to begin trace from.
            
            to_node : `str`

                Node to end trace at.
            
            direction : `str`

                Either `x` or `y`.
            
            Returns
            -------
            An object of type `BeamTrace` containing the data of the trace.
            """
            return model.beam_trace(q_in, from_node, to_node, direction=direction)