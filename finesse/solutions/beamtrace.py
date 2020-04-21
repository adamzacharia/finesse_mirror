"""
Output data structure for non-utility beam trace executions.
"""

import abc
from collections import OrderedDict, namedtuple
from copy import deepcopy

import networkx as nx
import numpy as np

from finesse.components import Laser
from finesse.solutions.base import BaseSolution
from finesse.utilities import SI, SI_VALUE, SI_LABEL
from finesse.utilities.maths import beam_radius, gouy_phase

TraceDataEntry = namedtuple("TraceDataEntry", "qx qy set_mode")


class ABCDSolution(BaseSolution):
    """Solution for a composite ABCD calculation.

    Parameters
    ----------
    M : array-like or two-element tuple of array-like
        The ABCD matrix / matrices.

    direction : str
        Direction / plane of computation.

        ``"both"`` indicates that `M` is a tuple of the ABCD matrices
        computed over both the tangential and sagittal planes.

        ``"x"`` implies M is the ABCD matrix computed over the tangential plane.

        ``"y"`` implies M is the ABCD matrix computed over the sagittal plane.

    symbolic : bool
        Flag indicating whether the calculations are symbolic.
    """

    def __init__(self, name, M, direction, symbolic):
        super().__init__(name)
        self.empty = False  # tree drawing fill circle

        # NOTE _Mx and _My will be arrays of shape (N, 2, 2) if
        #      symbolic is True (i.e. sequences of the symbolic
        #      ABCD matrices gathered along the path)

        if direction == "both":
            if not hasattr(M, "__getitem__") or len(M) != 2:
                raise ValueError(
                    "Expected a sequence of size 2 for M but "
                    f"got a sequence of size {len(M)}"
                )

            self._Mx, self._My = M
        elif direction == "x":
            self._Mx = M
            self._My = None
        elif direction == "y":
            self._Mx = None
            self._My = M

        self.__direction = direction
        self.__symbolic = symbolic

    @property
    def Mx(self):
        if self.__symbolic:
            ms_x = np.array(self._Mx, dtype=np.float64)
            return np.linalg.multi_dot(ms_x)

        return self._Mx

    @property
    def My(self):
        if self.__symbolic:
            ms_y = np.array(self._My, dtype=np.float64)
            return np.linalg.multi_dot(ms_y)

        return self._My

    @property
    def M(self):
        if self.__direction == "x":
            return self.Mx

        if self.__direction == "y":
            return self.My

        return self.Mx, self.My

    # properties to get the symbolic ABCDs if the user wants them
    # -> useful for symbolic ABCD stuff where they can be applied
    #    to some beam parameter (which could also be symbolic) and
    #    then the resulting q can be eval'd with arbitrary kwargs

    @property
    def Mx_sym(self):
        if not self.__symbolic:
            raise Exception(f"ABCD matrix {self.name} is not symbolic.")

        return np.linalg.multi_dot(self._Mx)

    @property
    def My_sym(self):
        if not self.__symbolic:
            raise Exception(f"ABCD matrix {self.name} is not symbolic.")

        return np.linalg.multi_dot(self._My)

    @property
    def M_sym(self):
        if self.__direction == "x":
            return self.Mx_sym

        if self.__direction == "y":
            return self.My_sym

        return self.Mx_sym, self.My_sym

    # FIXME (sjr) figure out what to do with these now that _Mx, _My are (N, 2, 2)
    #             arrays of symbols / operations if self.__symbolic is true

    """
    @property
    def A(self):
        if self.__direction == "x":
            return self._Mx[0][0]

        if self.__direction == "y":
            return self._My[0][0]

        return self._Mx[0][0], self._My[0][0]

    @property
    def B(self):
        if self.__direction == "x":
            return self._Mx[0][1]

        if self.__direction == "y":
            return self._My[0][1]

        return self._Mx[0][1], self._My[0][1]

    @property
    def C(self):
        if self.__direction == "x":
            return self._Mx[1][0]

        if self.__direction == "y":
            return self._My[1][0]

        return self._Mx[1][0], self._My[1][0]

    @property
    def D(self):
        if self.__direction == "x":
            return self._Mx[1][1]

        if self.__direction == "y":
            return self._My[1][1]

        return self._Mx[1][1], self._My[1][1]
    """

    def eval(self, **kwargs):
        """Evaluate the symbolic ABCD matrix / matrices.

        Computes the numeric form of the ABCD matrix / matrices using
        the ``eval`` method of each parameter reference **OR** the
        corresponding value in `kwargs`.

        Note that the arguments specified in `kwargs` must be given as
        ``<component_name>_<param_name>``. For example, if there exists
        a mirror called ``ITM`` then to substitute a custom value for
        the the radius of curvature of this mirror in the x-direction, you
        must use ``ITM_Rcx`` in the argument list to this method.

        The values specified for keyword-arguments can be `np.ndarray`
        objects. If multiple parameter substitutes are array-like then
        this method will construct a grid of the correct dimensions over
        which to perform the evaluations.

        Parameters
        ----------
        kwargs : keyword-arguments, optional
            Optional substitute parameters.

        Returns
        -------
        out : tuple, :class:`numpy.ndarray`
            A tuple of matrices or a single matrix for the evaluated
            ABCD(s), dependent upon the direction property of this object.
        """
        if not kwargs:
            return self.M

        # TODO (sjr) Evaluate each ABCD matrix in (N, 2, 2) using the given
        #            kwargs and then do np.linalg.multi_dot on result


class BaseTraceSolution(BaseSolution, metaclass=abc.ABCMeta):
    """Base class to store the results of a beam trace.

    Concrete subclasses store beam trace results for simulations (through calls to
    :meth:`.Model.beam_trace`) and utilities (through calls to :meth:`.Model.utility_trace`).

    Parameters
    ----------
    trace_results : OrderedDict
        The results of the beam trace.

    model : :class:`.Model`
        The model instance associated with the trace.
    """

    def __init__(self, name, trace_results):
        super().__init__(name)
        self._data = trace_results
        self.empty = False  # tree drawing fill circle

    @abc.abstractmethod
    def __str__(self):
        raise NotImplementedError

    def print(self):
        print(str(self))

    def __getitem__(self, node):
        return self._data[node]

    def get(self, node, default=None):
        return self._data.get(node, default)

    @property
    def data(self):
        return deepcopy(self._data)


class SimulationTraceSolution(BaseTraceSolution):
    """Trace solution for a simulation."""

    def __init__(self, name, trace_results, model, gather_info=True):
        super().__init__(name, trace_results)

        if gather_info:
            self.__informative = OrderedDict()
            self.__astigmatism = any([qx != qy for qx, qy, _ in self._data.values()])
            for node, (qx, qy, _) in self._data.items():
                if self.__astigmatism:
                    self.__informative[node] = (
                        qx,
                        beam_radius(qx.q, qx.nr, qx.wavelength),
                        gouy_phase(qx.q),
                        qy,
                        beam_radius(qy.q, qy.nr, qy.wavelength),
                        gouy_phase(qy.q),
                    )
                else:
                    self.__informative[node] = (
                        qx,
                        beam_radius(qx.q, qx.nr, qx.wavelength),
                        gouy_phase(qx.q),
                    )

            self.__ordered = self.__ordered_informative(model)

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

    def print(self, path=None):
        if path is None:
            super().print()
        else:
            path_map = {node: self.__informative[node] for node in path.nodes_only}
            print(self.__make_table(path_map))

    def __ordered_informative(self, model):
        lsr_nodes = [
            n for n in self.__informative.keys() if isinstance(n.component, Laser)
        ]
        if not lsr_nodes:
            return None

        lsr_out_nodes = list(filter(lambda x: not x.is_input, lsr_nodes))

        ordered = OrderedDict()
        # traverse the network from the laser outputs
        for lsr_node in lsr_out_nodes:
            dfs = list(
                nx.dfs_preorder_nodes(model.optical_network, source=lsr_node.full_name)
            )

            for node_name in dfs:
                node = model.network.nodes[node_name]["weakref"]()
                ordered[node] = self.__informative[node]

        # tack on nodes which weren't directly reachable from a laser source traversal
        unreachable = set(self.__informative.keys()).difference(ordered.keys())
        for node in unreachable:
            ordered[node] = self.__informative[node]

        return ordered

    def __make_table(self, data):
        from tabulate import tabulate

        table = []
        headers = ["Optical node"]

        if self.__astigmatism:
            headers.extend(
                [
                    "Beam parameter qx (tangential)",
                    "Beam size [cm]",
                    "Gouy phase [deg]",
                    "Beam parameter qy (sagittal)",
                    "Beam size [cm]",
                    "Gouy phase [deg]",
                ]
            )
            for node, (qx, w_x, gouy_x, qy, w_y, gouy_y) in data.items():
                gouy_x = np.degrees(gouy_x)
                gouy_y = np.degrees(gouy_y)
                w_x /= SI_VALUE[SI.CENTI]
                w_y /= SI_VALUE[SI.CENTI]
                table.append([node.full_name, qx, w_x, gouy_x, qy, w_y, gouy_y])
        else:
            headers.extend(["Beam parameter q", "Beam size [cm]", "Gouy phase [deg]"])

            for node, (q, w, gouy) in data.items():
                gouy_x = np.degrees(gouy)
                w /= SI_VALUE[SI.CENTI]
                table.append([node.full_name, q, w, gouy])

        return tabulate(table, headers, tablefmt="fancy_grid", missingval="None")

    def __str__(self):
        return self.__make_table(self.__ordered)


class UtilityTraceSolution(BaseTraceSolution):
    """Trace solution for utilities."""

    def __init__(self, name, trace_results, q_in, q_out, **kwargs):
        super().__init__(name, trace_results, **kwargs)
        self.q_in = q_in
        self.q_out = q_out

    def __str__(self):
        from tabulate import tabulate

        table = []
        headers = [
            "Name",
            "z [m]",
            "w0 [mm]",
            "Beam radius [mm]",
            "RoC [m]",
            "Acc. Gouy [deg]",
            "q",
        ]
        nodes = self._data["nodes"]
        comps = self._data["components"]

        table = [
            [
                comp.name,
                self._data[comp]["z"],
                self._data[nodes[comps.index(comp)]]["q"].w0 / 1e-3,
                self._data[nodes[comps.index(comp)]]["q"].w / 1e-3,
                self._data[nodes[comps.index(comp)]]["q"].Rc,
                self._data[comp]["gouy"],
                self._data[comp]["qout"],
            ]
            for comp in comps
            if not self._data[comp]["is_space"]
        ]

        return tabulate(table, headers, tablefmt="fancy_grid", missingval="None")

    @property
    def beamsizes(self):
        """The radii of the beam at each node in the path.

        :getter: Returns a :class:`numpy.ndarray` of beam sizes at each node
                 ordered by the path sequence (read-only).
        """
        data = [self._data[node] for node in self._data["nodes"]]

        ws = np.vectorize(lambda n: n["q"].w)
        return ws(data)

    @property
    def distances(self):
        data = [self._data[comp] for comp in self._data["components"]]

        zs = np.vectorize(lambda c: c["z"])
        return zs(data)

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

        data = self._data

        fig = plt.figure()
        ax1 = plt.subplot(211)
        ax2 = plt.subplot(212)

        w_max = 0
        g_max = 0
        gouy = 0

        for comp, from_node in zip(data["components"], data["nodes"]):
            gouy = data[comp]["gouy_i"]
            gouy_ref = data[comp]["gouy_ref"]

            if data[comp]["is_space"]:
                L = data[comp]["L"]
                q = data[from_node]["q"]
                z = data[from_node]["z"]
                _z = np.linspace(0, L, 1000)
                g = np.rad2deg(q.gouy(_z + q.z))
                # want to plot accumulated gouy phase so need to use
                # a reference from where it started
                _g = gouy + g - gouy_ref
                w = q.beamsize(_z + q.z) / SI_VALUE[w_scale]
                w_max = max(w_max, w.max())
                g_max = max(g_max, _g.max())
                ax1.plot(z + _z, w)
                ax2.plot(z + _z, _g)
            else:
                z = data[comp]["z"]
                ax1.scatter(z, 0, marker="x", color="k")
                ax1.text(z, 0, comp.name + "\n", ha="center", va="bottom", zorder=100)

                ax2.scatter(z, 0, marker="x", color="k")
                ax2.text(z, 0, comp.name + "\n", ha="center", va="bottom", zorder=100)

        if markers is not None:
            for _, z in markers:
                ax1.scatter(z, 0, marker="x", color="r")
                ax1.text(z, 0, _ + "\n", ha="center", va="bottom", zorder=100)

                ax2.scatter(z, 0, marker="x", color="r")
                ax2.text(z, 0, _ + "\n", ha="center", va="bottom", zorder=100)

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

        if filename is not None:
            plt.savefig(filename)
        if show:
            plt.show()

        return fig, (ax1, ax2)
