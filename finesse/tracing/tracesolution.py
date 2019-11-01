"""
Output data structure for non-utility beam trace executions.
"""

import abc
from collections import OrderedDict, namedtuple
from copy import deepcopy

import networkx as nx
import numpy as np

from finesse.components import Laser
from finesse.gaussian import BeamParam
from finesse.utilities import SI, SI_VALUE, SI_LABEL

TraceDataEntry = namedtuple("TraceDataEntry", "qx qy set_mode")


class BaseTraceSolution(metaclass=abc.ABCMeta):
    """Base class to store the results of a beam trace.

    Concrete subclasses store beam trace results for simulations (through calls to
    :meth:`.Model.beam_trace`) and utilities (through calls to :meth:`.Model.beam_trace_path`).
    """
    def __init__(self, trace_results, symbolic, model):
        """Constructs a new instance of `BaseTraceSolution`.

        Parameters
        ----------
        trace_results : OrderedDict
            The results of the beam trace.

        symbolic : bool
            Flag notifying whether the trace was symbolic or not.

        model : :class:`.Model`
            The model instance associated with the trace.
        """
        if symbolic:
            raise NotImplementedError()
        self._data = trace_results
        self._symbolic = symbolic
        self.__model = model

    def __ordered_informative(self):
        lsr_nodes = [n for n in self.__informative.keys()
                     if isinstance(n.component, Laser)]
        if not lsr_nodes:
            return None

        lsr_out_node = lsr_nodes[0] if not lsr_nodes[0].is_input else lsr_nodes[1]
        # traverse the network from the laser output
        ordered = list(nx.dfs_preorder_nodes(
            self.__model.optical_network, source=lsr_out_node.full_name
        ))

        d = OrderedDict()
        for node_name in ordered:
            node = self.__model.network.nodes[node_name]["weakref"]()
            d[node] = self.__informative[node]

        # tack on nodes which weren't directly reachable from the laser source traversal
        unreachable = set(self.__informative.keys()).difference(d.keys())
        for node in unreachable:
            d[node] = self.__informative[node]

        return d

    @abc.abstractmethod
    def __str__(self):
        raise NotImplementedError

    def print(self):
        print(str(self))

    def __deepcopy__(self, memo):
        result = self._obj_copy()
        memo[id(self)] = result
        for k, v in self.__dict__.items():
            setattr(result, k, deepcopy(v, memo))
        return result

    @abc.abstractmethod
    def _obj_copy(self):
        raise NotImplementedError

    def __getitem__(self, node):
        return self._data[node]

    def get(self, node, default=None):
        return self._data.get(node, default)

    def evaluate(self, params=None):
        raise RuntimeError("evalulate can only be called on symbolic TraceSolution objects.")

        # TODO (sjr) might be able to re-use some of this for non-sympy symbolic evaluations
        #as_symbols = params is None
        #if params is None:
        #    params = {}
        #    for comp in self.__model.components:
        #        for p in comp._params:
        #            if p.symbol is not None:
        #                params[p.symbol] = p.value
        #    for space in self.__model.spaces:
        #        for p in space._params:
        #            if p.symbol is not None:
        #                params[p.symbol] = p.value

        #numeric = OrderedDict()

        #for node, (qx, qy, q_set_mode) in self._data.items():
        #    sub_params_x = {}
        #    sub_params_y = {}
        #    for sx in qx.free_symbols:
        #        if as_symbols:
        #            sub_params_x[sx] = params[sx]
        #        else:
        #            sub_params_x[sx] = params[str(sx)]
        #    for sy in qy.free_symbols:
        #        if as_symbols:
        #            sub_params_y[sy] = params[sy]
        #        else:
        #            sub_params_y[sy] = params[str(sy)]
        #    numeric[node] = TraceDataEntry(
        #        BeamParam(q=qx.subs(sub_params_x)),
        #        BeamParam(q=qy.subs(sub_params_y)),
        #        q_set_mode
        #    )

        #return TraceSolution(numeric, False, self.__model)

    @property
    def data_qx(self):
        """A copy of the underlying `data` dictionary but with only
        the tangential plane beam parameters selected.

        :getter: Returns a dictionary of traced nodes with corresponding
                 tangential plane beam parameters (read-only).
        """
        qxs = OrderedDict()
        for node, (qx, _, _) in self._data.items():
            qxs[node] = qx
        return qxs

    @property
    def data_qy(self):
        """A copy of the underlying `data` dictionary but with only
        the sagittal plane beam parameters selected.

        :getter: Returns a dictionary of traced nodes with corresponding
                 sagittal plane beam parameters (read-only).
        """
        qys = OrderedDict()
        for node, (_, qy, _) in self._data.items():
            qys[node] = qy
        return qys

    @property
    def component_positions(self):
        return [(comp, self._data[comp]['z'])
                for comp in self._data['components']
                if not self._data[comp]['is_space']]

    @abc.abstractmethod
    def plot(self, filename=None, show=True, w_scale=SI.MILLI, markers=None):
        raise NotImplementedError


class SimulationTraceSolution(BaseTraceSolution):
    """Trace solution for a simulation."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self._symbolic:
            self.__informative = OrderedDict()
            self.__astigmatism = any([qx != qy for qx, qy, _ in self._data.values()])
            for node, (qx, qy, _) in self._data.items():
                if self.__astigmatism:
                    self.__informative[node] = (qx, qx.w, qx.gouy(), qy, qy.w, qy.gouy())
                else:
                    self.__informative[node] = (qx, qx.w, qx.gouy())

    def __str__(self):
        from tabulate import tabulate

        table = []
        headers = ["Optical node"]

        ordered = self.__ordered_informative()
        if ordered is None: ordered = self.__informative

        if self.__astigmatism:
            headers.extend(["Beam parameter qx (tangential)", "Beam size [cm]", "Gouy phase [deg]",
                            "Beam parameter qy (sagittal)", "Beam size [cm]", "Gouy phase [deg]"])
            for node, (qx, w_x, gouy_x, qy, w_y, gouy_y) in ordered.items():
                gouy_x = np.degrees(gouy_x)
                gouy_y = np.degrees(gouy_y)
                w_x /= SI_VALUE[SI.CENTI]
                w_y /= SI_VALUE[SI.CENTI]
                table.append([node.full_name, qx, w_x, gouy_x, qy, w_y, gouy_y])
        else:
            headers.extend(["Beam parameter q", "Beam size [cm]", "Gouy phase [deg]"])

            for node, (q, w, gouy) in ordered.items():
                gouy_x = np.degrees(gouy)
                w /= SI_VALUE[SI.CENTI]
                table.append([node.full_name, q, w, gouy])

        return tabulate(table, headers, tablefmt="fancy_grid", missingval="None")

    def _obj_copy(self):
        return type(self)(
            deepcopy(self._data), self._symbolic, self.__model
        )

    def plot(self, filename=None, show=True, w_scale=SI.MILLI, markers=None):
        raise NotImplementedError


class UtilityTraceSolution(BaseTraceSolution):
    """Trace solution for utilities."""
    def __init__(self, trace_results, symbolic, model, q_in, q_out, **kwargs):
        super().__init__(trace_results, symbolic, model, **kwargs)
        self.q_in = q_in
        self.q_out = q_out

    def __str__(self):
        from tabulate import tabulate

        table = []
        headers = ["Name", "z [m]", "w0 [mm]", "Beam radius [mm]",
                   "RoC [m]", "Acc. Gouy [deg]", "q"]
        nodes = self._data["nodes"]
        comps = self._data["components"]

        table = [
            [
                comp.name,
                self._data[comp]['z'],
                self._data[nodes[comps.index(comp)]]['q'].w0/1e-3,
                self._data[nodes[comps.index(comp)]]['q'].w/1e-3,
                self._data[nodes[comps.index(comp)]]['q'].Rc,
                self._data[comp]['gouy'],
                self._data[comp]['qout']
            ] for comp in comps if not self._data[comp]['is_space']
        ]

        first_node = nodes[1] if nodes[0].is_input else nodes[0]

        table.insert(
            0,
            [
                first_node,
                0,
                self._data[first_node]['q'].w0/1e-3,
                self._data[first_node]['q'].w/1e-3,
                self._data[first_node]['q'].Rc,
                0,
                self._data[first_node]['q'],
            ]
        )

        last_space_node = nodes[-2] if nodes[-1].is_input else nodes[-1]

        table.append([
            last_space_node.full_name,
            self._data[last_space_node]['z'],
            self._data[last_space_node]['q'].w0/1e-3,
            self._data[last_space_node]['q'].w/1e-3,
            self._data[last_space_node]['q'].Rc,
            self._data[last_space_node]['gouy'],
            self._data[last_space_node]['q'],
        ])

        return tabulate(table, headers, tablefmt="fancy_grid", missingval="None")

    def _obj_copy(self):
        return type(self)(
            deepcopy(self._data), self._symbolic, self.__model, q_in=self.q_in, q_out=self.q_out
        )

    @property
    def data_qx(self):
        """A copy of the underlying `data` dictionary but with only
        the tangential plane beam parameters selected.

        :getter: Returns a dictionary of traced nodes with corresponding
                 tangential plane beam parameters (read-only).
        """
        raise RuntimeError("data_qx can only be accessed for simulation type traces.")

    @property
    def data_qy(self):
        """A copy of the underlying `data` dictionary but with only
        the sagittal plane beam parameters selected.

        :getter: Returns a dictionary of traced nodes with corresponding
                 sagittal plane beam parameters (read-only).
        """
        raise RuntimeError("data_qy can only be accessed for simulation type traces.")

    def beam_path_size(self, lstart=0, lstop=None, npoints=1000):
        """Computes the beam size and gouy phase as a function of distance along the optical axis.

        Parameters
        ----------
        lstart, lstop : :class:`float`, optional
            The start and stop positions to compute. Defaults to 0 and the position of the last
            component, respectively.

        npoints : :class:`int`, optional
            The number of points to plot. Defaults to 1000.

        Returns
        -------
        zpath : :class:`np.ndarray`
            The distance along the optical axis between `lstart` and `lstop` with `npoints` points.

        wpath, gpath : :class:`np.ndarray`
            The beam size and gouy phase as a function of `zpath`.
        """
        data = self._data
        gouy = 0

        # Position of last component.
        llast = sum([data[comp]['L'] for comp in data['components'] if data[comp]['is_space']])

        if lstop is None:
            # Use last component position.
            lstop = llast

        # Distance along optical axis.
        zpath = np.linspace(lstart, lstop, npoints)
        # Beam size and gouy phase at a particular position on the optical axis.
        wpath = np.zeros_like(zpath)
        gpath = np.zeros_like(zpath)

        # Set first index to initial parameters.
        first_node = data[data['nodes'][0]]
        wpath[0] = first_node['q'].beamsize()
        gpath[0] = 0

        def compute(dl, q, z, gref):
            # Indices of zpath which lie in this space.
            zind = np.where(np.logical_and(zpath > z, zpath <= (z + dl)))
            # Distance steps from zero for this space.
            dz = zpath[zind] - z

            g = np.degrees(q.gouy(q.z + dz))
            w = q.beamsize(q.z + dz)
            wpath[zind] = w
            # want to plot accumulated gouy phase so need to use
            # a reference from where it started
            gpath[zind] = g + gref

        if lstart < 0:
            raise NotImplementedError("backwards propagation not yet implemented")

        space_params = []

        # Build parameters from spaces between start and end node.
        for comp, from_node in zip(data['components'], data['nodes']):
            if not data[comp]['is_space']:
                continue
            L = data[comp]['L']
            q = data[from_node]['q']
            z = data[from_node]['z']
            gref = data[comp]['gouy_i'] - data[comp]['gouy_ref']
            space_params.append((L, q, z, gref))

        for params in space_params:
            compute(*params)

        return zpath, wpath, gpath

    def plot(self, filename=None, show=True, w_scale=SI.MILLI, markers=None, **kwargs):
        """Plots the beam size and Gouy phase as a function of distance along the optical axis.

        The positions of components along the traced path can be optionally marked on the figure.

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

        Other Parameters
        ----------------

        lstart, lstop : :class:`float`, optional
            The start and stop positions to compute. Defaults to 0 and the position of the last
            component, respectively.

        npoints : :class:`int`, optional
            The number of points to plot. Defaults to 1000.

        Returns
        -------
        fig, axes : :class:`matplotlib.figure.Figure`, tuple of :class:`matplotlib.axis.Axis`
            A tuple of the figure and another tuple containing the two axis handles.
        """
        import matplotlib.pyplot as plt

        zpath, wpath, gpath = self.beam_path_size(**kwargs)

        wpath /= SI_VALUE[w_scale]

        fig = plt.figure()
        ax1 = plt.subplot(211)
        ax2 = plt.subplot(212)

        # Plot beam size and gouy phase.
        ax1.plot(zpath, wpath)
        ax2.plot(zpath, gpath)

        xlim = (min(zpath), max(zpath))

        # Plot optic positions.
        for comp in self._data['components']:
            if not self._data[comp]['is_space']:
                z = self._data[comp]['z']
                if not xlim[0] < z < xlim[1]:
                    continue

                ax1.scatter(z, 0, marker='x', color='k')
                ax1.text(z, 0, comp.name+"\n", ha="center", va='bottom', zorder=100)

                ax2.scatter(z, 0, marker='x', color='k')
                ax2.text(z, 0, comp.name+"\n", ha="center", va='bottom', zorder=100)

        if markers is not None:
            for _, z in markers:
                if not xlim[0] < z < xlim[1]:
                    continue

                ax1.scatter(z, 0, marker='x', color='r')
                ax1.text(z, 0, _+"\n", ha="center", va='bottom', zorder=100)

                ax2.scatter(z, 0, marker='x', color='r')
                ax2.text(z, 0, _+"\n", ha="center", va='bottom', zorder=100)

        ax1.grid(True, zorder=-10)
        ax1.set_xlim(xlim)

        if w_scale is None:
            ax1.set_ylabel("Beam size (m)")
        else:
            ax1.set_ylabel("Beam size ({}m)".format(SI_LABEL[w_scale]))

        ax1.set_xlabel("Distance (m)")
        ax1.set_ylim(0, max(wpath))
        ax2.set_xlim(xlim)
        ax2.grid(True, zorder=-10)
        ax2.set_ylabel("Gouy phase (°)")
        ax2.set_xlabel("Distance (m)")
        ax2.set_ylim(0, max(gpath))

        plt.tight_layout()

        if filename is not None:
            plt.savefig(filename)
        if show:
            plt.show()

        return fig, (ax1, ax2)
