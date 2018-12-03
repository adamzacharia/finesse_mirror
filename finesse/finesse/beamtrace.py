"""
Tools for tracing Gaussian beams through a Finesse :class:`.Model`
instance.
"""

import enum
from copy import deepcopy
from collections import OrderedDict
from functools import reduce
import networkx as nx
import numpy as np
from .components import Beamsplitter, Mirror, Space
from .components.node import QSetMode
from .exceptions import NodeException
from .utilities import SI, SI_VALUE, SI_LABEL, apply_ABCD, attached_refractive_indices

class TraceType(enum.Enum):
    """Enum determining the type of tracing algorithm
    to be run by a :class:`.Tracer` object.
    """
    SIMULATION = 0
    UTILITY = 1
    ABCD = 3
    RT_ABCD = 2
    CAVPOWER = 4

class Tracer(object):
    """
    An object handling any type of tracing to be performed on a model
    or components of a model. This includes the beam tracing required
    for HOM simulations and utility beam traces with custom input beam
    parameters; as well as computations such as round-trip ABCD matrices
    for :class:`.Cavity` objects.
    """
    def __init__(self, model, gauss=None):
        """Constructs a new instance of `Tracer` with the specified properties.

        Parameters
        ----------
        model : :class:`.Model`

            The model to be associated with the tracer.

        gauss : dict

            Dictionary of nodes [keys] and (qx, qy) tuples [values]
            containing user set "gauss commands".
        """
        self.out = {} # holds nodes as keys and (qx, qy, QSetMode) as values
        self.__model = model
        self.__identity = np.matrix([[1.0, 0.0], [0.0, 1.0]])

        if gauss is not None:
            if not hasattr(gauss, "items"):
                raise TypeError("gauss arg must be an associative container type")
            for node, qtuple in gauss.items():
                self.out[node] = (qtuple[0], qtuple[1], QSetMode.USER)
                # TODO: change Model.set_node_beamparam so that neither qx nor qy
                # can be None for any node - could cause problems later on if we
                # allow certain directions to still be None
                self.out[node.opposite] = (
                    -qtuple[0].conjugate() if qtuple[0] is not None else None,
                    -qtuple[1].conjugate() if qtuple[1] is not None else None,
                    QSetMode.USER
                )

    def run(self, trace_type, **kwargs):
        """Runs a tracing algorithm given by the `trace_type` parameter used, see
        :class:`.TraceType` for the options available.
        """
        if not isinstance(trace_type, TraceType):
            raise TypeError("trace_type arg must be of type finesse.beamtrace.TraceType")

        if (trace_type == TraceType.SIMULATION or
                trace_type == TraceType.UTILITY or
                trace_type == TraceType.ABCD):
            from_node = kwargs["from_node"]
            to_node = kwargs["to_node"]
            try: via_node = kwargs["via_node"]
            except KeyError: via_node = None

            try: path = self.__model.full_path(from_node, to_node, via_node=via_node)
            except (NodeException, nx.exception.NetworkXNoPath): raise

            if trace_type == TraceType.SIMULATION:
                try: from_user = kwargs["from_user"]
                except KeyError: from_user = False
                self.__run_simtrace(path, from_user)

            elif trace_type == TraceType.UTILITY:
                q_in = kwargs["q_in"]
                try: datax = kwargs["datax"]
                except KeyError: datax = None
                try: datay = kwargs["datay"]
                except KeyError: datay = None
                if datax is None and datay is None:
                    raise ValueError("datax and datay args cannot both be None "
                                     "when performing a TraceType.UTILITY trace")
                return self.__run_utiltrace(path, q_in, datax, datay)

            elif trace_type == TraceType.ABCD:
                return self.__run_abcd(path, round_trip=False)

        # use the path already stored by Cavity instances rather
        # than recomputing it for RT ABCD and cavity power tracing
        elif (trace_type == TraceType.RT_ABCD or
                  trace_type == TraceType.CAVPOWER):
            path = kwargs["cavity_path"]
            if trace_type == TraceType.RT_ABCD:
                return self.__run_abcd(path, round_trip=True)
            if trace_type == TraceType.CAVPOWER:
                return self.__run_cavpower(path)

    def clear(self):
        """Clears the output of the previous trace performed using this object."""
        self.out.clear()

    def __run_abcd(self, path, round_trip=False):
        """Runs a round-trip ABCD matrix trace - to be used
        by instances of :class:`.Cavity`.

        Returns
        -------
        out : tuple of :class:`numpy.matrix`
            The round-trip ABCD matrices in both directions.
        """
        matrices_x = []
        matrices_y = []
        reflection_transform = np.matrix([[-1.0, 0.0], [0.0, -1.0]])

        for i, (curr_node, to_comp) in enumerate(path):
            if to_comp != path[-1][1]:
                next_node = path[i+1][0]
            else:
                # at final component => set next_node to first in path
                # to compute our final reflection matrix for round-trip
                if round_trip:
                    next_node = path[0][0]
                else:
                    break

            Mabcd_x = to_comp.ABCD(curr_node, next_node, direction='x')

            # co-ordinate system transformation on reflection due
            # to rotation around vertical axis (inversion)
            if isinstance(to_comp, Mirror):
                if curr_node.attached_space == next_node.attached_space:
                    Mabcd_x = reflection_transform*Mabcd_x
            elif isinstance(to_comp, Beamsplitter):
                if (('1' in curr_node.port.name and '2' in next_node.port.name) or
                        ('2' in curr_node.port.name and '1' in next_node.port.name) or
                        ('3' in curr_node.port.name and '4' in next_node.port.name) or
                        ('4' in curr_node.port.name and '3' in next_node.port.name)):
                    Mabcd_x = reflection_transform*Mabcd_x

            Mabcd_y = to_comp.ABCD(curr_node, next_node, direction='y')

            matrices_x.append(Mabcd_x)
            matrices_y.append(Mabcd_y)

        return reduce(np.dot, matrices_x), reduce(np.dot, matrices_y)

    def __run_cavpower(self, path):
        """Runs a cavity power trace - to be used by instances
        of :class:`.Cavity`.

        Returns
        -------
        The power in the cavity as a fraction of the input power.
        """
        cav_power = 1.0
        for i, (curr_node, to_comp) in enumerate(path):
            # at final component => set next_node to first in path
            # to compute our final reflection
            if to_comp == path[-1][1]:
                next_node = path[0][0]
            else:
                next_node = path[i+1][0]
            if isinstance(to_comp, Mirror):
                if curr_node.attached_space == next_node.attached_space: #reflection
                    cav_power *= to_comp.R
                else: # transmission
                    cav_power *= to_comp.T
            elif isinstance(to_comp, Beamsplitter):
                if (('1' in curr_node.port.name and '2' in next_node.port.name) or
                        ('2' in curr_node.port.name and '1' in next_node.port.name) or
                        ('3' in curr_node.port.name and '4' in next_node.port.name) or
                        ('4' in curr_node.port.name and '3' in next_node.port.name)): # reflection
                    cav_power *= to_comp.R
                else: # transmission
                    cav_power *= to_comp.T
        return cav_power

    def __run_simtrace(self, path, from_user=False):
        """Runs a beam trace required for HOM simulations, this method
        fills / reinitialises the `tracer.out` dictionary.
        """
        for i, (curr_node, to_comp) in enumerate(path):
            if to_comp != path[-1][1]:
                next_node = path[i+1][0]
                Mabcd_x = to_comp.ABCD(curr_node, next_node, direction='x')
                Mabcd_y = to_comp.ABCD(curr_node, next_node, direction='y')
            else:
                next_node = curr_node
                Mabcd_x = self.__identity
                Mabcd_y = self.__identity

            # get the refractive indices of the spaces attached
            # to the current and next node
            curr_node_nr, next_node_nr = attached_refractive_indices(
                curr_node, next_node, to_comp
            )

            if (not next_node in self.out.keys() or
                    #self.out[next_node][2] == QSetMode.AUTO or
                    self.out[next_node][0] is None or self.out[next_node][1] is None):
                qx = apply_ABCD(Mabcd_x, self.out[curr_node][0], curr_node_nr, next_node_nr)
                qy = apply_ABCD(Mabcd_y, self.out[curr_node][1], curr_node_nr, next_node_nr)
                self.out[next_node] = (qx, qy, QSetMode.USER if from_user else QSetMode.AUTO)
                # get the opposite direction node and set q to -q.conjugate
                self.out[next_node.opposite] = (
                    -qx.conjugate(),
                    -qy.conjugate(),
                    QSetMode.USER if from_user else QSetMode.AUTO
                )

    def __run_utiltrace(self, path, q_in, datax, datay):
        """Runs a utility beam trace using a user-specified input
        beam parameter at a given node.
        """
        qs_x = [q_in]
        qs_y = [q_in]
        L = 0.0
        gouy_x = 0.0
        gouy_y = 0.0
        _gouys_x = [0.0]
        _gouys_y = [0.0]
        gouy_ref_x = None
        gouy_ref_y = None

        if datax is not None:
            datax['nodes'] = [pair[0] for pair in path]
            datax['components'] = [pair[1] for pair in path]
        if datay is not None:
            datax['nodes'] = [pair[0] for pair in path]
            datax['components'] = [pair[1] for pair in path]

        for i, (curr_node, to_comp) in enumerate(path):
            if to_comp != path[-1][1]:
                next_node = path[i+1][0]
                Mabcd_x = to_comp.ABCD(curr_node, next_node, direction='x')
                Mabcd_y = to_comp.ABCD(curr_node, next_node, direction='y')
            else:
                next_node = curr_node
                Mabcd_x = self.__identity
                Mabcd_y = self.__identity

            # get the refractive indices of the spaces attached
            # to the current and next node
            curr_node_nr, next_node_nr = attached_refractive_indices(
                curr_node, next_node, to_comp
            )

            qx_new = apply_ABCD(Mabcd_x, qs_x[-1], curr_node_nr, next_node_nr)
            qy_new = apply_ABCD(Mabcd_y, qs_y[-1], curr_node_nr, next_node_nr)

            if not Mabcd_x[1, 0]:
                gouy_x = _gouys_x[-1]
                gouy_ref_x = None
            if not Mabcd_y[1, 0]:
                gouy_y = _gouys_y[-1]
                gouy_ref_y = None

            if isinstance(to_comp, Space):
                qx = qs_x[-1]
                qy = qs_y[-1]
                z = np.linspace(0, to_comp.L, 1000)
                gx = np.degrees(qx.gouy(z + qx.z))
                gy = np.degrees(qy.gouy(z + qy.z))

                if gouy_ref_x is None: gouy_ref_x = gx[0]
                if gouy_ref_y is None: gouy_ref_y = gy[0]

                _gouys_x = gouy_x + gx - gouy_ref_x
                _gouys_y = gouy_y + gy - gouy_ref_y

                if datax is not None:
                    datax[curr_node] = {'q' : qs_x[-1], 'z' : L, 'gouy' : _gouys_x[0]}
                if datay is not None:
                    datay[curr_node] = {'q' : qs_y[-1], 'z' : L, 'gouy' : _gouys_y[0]}

                L += to_comp.L
            else:
                if datax is not None:
                    datax[curr_node] = {'q' : qs_x[-1], 'L' : L, 'gouy' : _gouys_x[-1]}
                if datay is not None:
                    datay[curr_node] = {'q' : qs_y[-1], 'L' : L, 'gouy' : _gouys_y[-1]}

            if datax is not None:
                datax[to_comp] = {
                    'qin' : qs_x[-1],
                    'qout' : qx_new,
                    'z' : L,
                    'gouy' : _gouys_x[-1],
                    'gouy_i' : gouy_x,
                    'gouy_ref' : gouy_ref_x,
                    'is_space': isinstance(to_comp, Space)
                }
            if datay is not None:
                datay[to_comp] = {
                    'qin' : qs_y[-1],
                    'qout' : qy_new,
                    'z' : L,
                    'gouy' : _gouys_y[-1],
                    'gouy_i' : gouy_y,
                    'gouy_ref' : gouy_ref_y,
                    'is_space' : isinstance(to_comp, Space)
                }

            qs_x.append(qx_new)
            qs_y.append(qy_new)

            if isinstance(to_comp, Space):
                if datax is not None: datax[to_comp]['L'] = to_comp.L
                if datay is not None: datay[to_comp]['L'] = to_comp.L

        if datax is not None:
            trace_x = BeamTrace()
            trace_x.data = datax
            trace_x.q_in = q_in
            trace_x.q_out = qx_new
            trace_x.Mabcd = Mabcd_x

        if datay is not None:
            trace_y = BeamTrace()
            trace_y.data = datay
            trace_y.q_in = q_in
            trace_y.q_out = qy_new
            trace_y.Mabcd = Mabcd_y

        if datax is not None and datay is not None:
            return trace_x, trace_y
        if datax is not None: return trace_x
        return trace_y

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
                tablefmt='psql'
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
