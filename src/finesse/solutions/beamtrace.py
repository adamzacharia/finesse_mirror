"""
Output data structure for non-utility beam trace executions.
"""

import abc
from collections import OrderedDict, namedtuple

import numpy as np

from finesse.components import Cavity
from finesse.components.general import Connector
from finesse.components.node import Port, OpticalNode
from finesse.solutions.base import BaseSolution
from finesse.utilities import SI, SI_VALUE, SI_LABEL
from finesse.utilities.misc import is_iterable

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

        self._M = M
        self.__direction = direction
        self.__symbolic = symbolic

    @property
    def direction(self):
        """The plane in which this ABCD matrix was computed - 'x'
        for tangential, 'y' for sagittal.

        :getter: Returns the ABCD matrix plane.
        """
        return self.__direction

    @property
    def symbolic(self):
        """Indicates whether this ABCD solution is symbolic.

        :getter: Returns `True` if this stores symbolic expressions, `False` otherwise.
        """
        return self.__symbolic

    @property
    def M(self):
        """The underlying ABCD matrix as a :class:`numpy.ndarray`.

        :getter: Returns the underlying ABCD matrix.
        """
        return self._M

    def eval(self, **kwargs):
        """Evaluate the symbolic ABCD matrix.

        Computes the numeric form of the ABCD matrix using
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
        out : :class:`numpy.ndarray`
            A numeric matrix for the evaluated ABCD.
        """
        if not kwargs:
            return self.M

        # TODO (sjr) Evaluate each ABCD matrix in (N, 2, 2) using the given
        #            kwargs and then do np.linalg.multi_dot on result


class SymbolicPropagationSolution(BaseSolution):
    def __init__(self, name, node_info, comp_info, acc_gouy):
        super().__init__(name)
        self.node_info = node_info
        self.comp_info = comp_info
        self.total_acc_gouy = acc_gouy

        self.empty = False

    @property
    def full_ABCD(self):
        last_node_info = list(self._node_info.values())[-1]
        return last_node_info["ABCD"]

    def acc_gouy(self, *args, symbolic=True):
        agouy = 0

        for space in args:
            agouy += self._comp_info[space]["acc_gouy"]

        if not symbolic:
            return agouy.eval()

        return agouy

    def beamsize(self, at, connector_in=True, symbolic=True):
        if isinstance(at, OpticalNode):
            w = self._node_info[at]["q"].w
            if not symbolic:
                return w.eval()

            return w

        if isinstance(at, Connector):
            k = "q_in" if connector_in else "q_out"
            w = self._comp_info[at][k].w
            if not symbolic:
                return w.eval()

            return w

        raise TypeError(f"Invalid type for at: {at}")

    def __getitem__(self, key):
        if isinstance(key, OpticalNode):
            return self._node_info[key]

        if isinstance(key, Connector):
            return self._comp_info[key]

        raise TypeError(f"Invalid type for key: {key}")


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
        if isinstance(node, OpticalNode):
            return self._data[node]

        if isinstance(node, Port):
            in_q = self._data.get(node.i, None)
            out_q = self._data.get(node.o, None)

            if in_q is None and out_q is None:
                raise KeyError(f"Port {node} not in the trace data.")

            return {"i": in_q, "o": out_q}

        raise TypeError(
            "Expected key to be of type OpticalNode or Port "
            f"but got object of type: {type(node)}"
        )

    def get(self, node, default=None):
        """Gets the beam parameter(s) at the specified node / port.

        Note that `node` can be an instance of :class:`.OpticalNode`, resulting in
        this method returning qx and qy for that specific node, *or* is can be an
        object of type :class:`.Port` - in which case a dictionary of both the
        input and output node beam parameters are returned.

        Parameters
        ----------
        node : :class:`.OpticalNode` or :class:`.Port`
            The node or port to access.

        default : any, optional; default: None
            The value to return if `node` does not exist within the trace data.
        """
        try:
            return self[node]
        except KeyError:
            return default
        except TypeError:
            raise

    def items(self):
        return self._data.items()

    def values(self):
        return self._data.values()

    def keys(self):
        return self._data.keys()

    @property
    def data(self):
        return self._data


class SimulationTraceSolution(BaseTraceSolution):
    """Trace solution for a simulation."""

    def __init__(self, name, trace_results, model):
        super().__init__(name, trace_results)
        self.__forest = model._trace_forest

    def __str_q(self, q=None, node=None):
        if node is not None:
            qx, qy = self._data[node]
        if q is not None:
            if isinstance(q, tuple):
                qx, qy = q
            else:
                qx = qy = q

        format_q = lambda q: f"{q.real:.2f} + {q.imag:.2f}j"

        if qx != qy:
            return f"qx = {format_q(qx)}, qy = {format_q(qy)}"

        return f"q = {format_q(qx)}"

    def __draw_tree(self, tree, lpad, lines):
        branch = "├─"
        pipe = "│"
        end = "╰─"
        dash = "─"

        ltree = tree.left
        rtree = tree.right

        if ltree is not None:
            s = branch + dash
            if rtree is None:
                s = end + dash
                pad = "   "
            else:
                s = branch + dash
                pad = pipe + "   "
            lines.append(
                lpad
                + s
                + "o"
                + " "
                + ltree.node.full_name
                + ": ["
                + self.__str_q(node=ltree.node)
                + "]"
            )
            self.__draw_tree(ltree, lpad + pad, lines)

        if rtree is not None:
            s = end + dash
            pad = "   "
            lines.append(
                lpad
                + s
                + "o"
                + " "
                + rtree.node.full_name
                + ": ["
                + self.__str_q(node=rtree.node)
                + "]"
            )
            self.__draw_tree(rtree, lpad + pad, lines)

    @property
    def data_qx(self):
        """A copy of the underlying `data` dictionary but with only
        the tangential plane beam parameters selected.

        :getter: Returns a dictionary of traced nodes with corresponding
                 tangential plane beam parameters (read-only).
        """
        qxs = OrderedDict()
        for node, (qx, _) in self._data.items():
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
        for node, (_, qy) in self._data.items():
            qys[node] = qy
        return qys

    def __str__(self):
        all_trees = ""

        cav_info = lambda cav: f"({self.__str_q(q=cav.q)}, g = {cav.g})"

        for tree in self.__forest.forest:
            lines = [
                "    "
                + "o"
                + " "
                + tree.node.full_name
                + ": ["
                + self.__str_q(node=tree.node)
                + "]"
            ]
            self.__draw_tree(tree, "", lines)
            tree_s = "\n    ".join(lines)

            dep = tree.dependency
            if tree.is_source and isinstance(dep, Cavity):
                all_trees += (
                    f"\nInternal trace of cavity: {dep.name} {cav_info(dep)}\n\n"
                )
            else:
                all_trees += f"\nDependency: {dep.name}\n\n"
            all_trees += tree_s + "\n"

        return all_trees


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

    def plot(self, filename=None, show=True, w_scale=SI.MILLI, ignore=None):
        """Plots the beam size and accumulated Gouy phase as a function of distance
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

        ignore : component, sequence, optional
            A component or list of components which will not have their
            markers placed on the figure.

        Returns
        -------
        fig, axes : :class:`matplotlib.figure.Figure`
            The figure handle.

        axs: tuple of :class:`matplotlib.axis.Axis`
            Handles to the beam size axis and the accumulated Gouy phase axis.
        """
        import matplotlib.pyplot as plt

        data = self._data

        fig, axs = plt.subplots(2, 1, sharex=True)
        ax1, ax2 = axs

        w_max = 0
        g_max = 0
        gouyp = 0

        for comp, from_node in zip(data["components"], data["nodes"]):
            gouyp = data[comp]["gouy_i"]
            gouy_ref = data[comp]["gouy_ref"]

            if data[comp]["is_space"]:
                L = data[comp]["L"]
                q = data[from_node]["q"]
                z = data[from_node]["z"]
                _z = np.linspace(0, L, 1000)
                g = np.degrees(q.gouy(_z + q.z))
                # want to plot accumulated gouy phase so need to use
                # a reference from where it started
                _g = gouyp + g - gouy_ref
                w = q.beamsize(_z + q.z) / SI_VALUE[w_scale]
                w_max = max(w_max, w.max())
                g_max = max(g_max, _g.max())
                ax1.fill_between(z + _z, w, -w, color="r")
                ax2.plot(z + _z, _g)

        if ignore is None:
            ignore = []
        if not is_iterable(ignore):
            ignore = [ignore]

        for comp in data["components"]:
            if not data[comp]["is_space"]:
                z = data[comp]["z"]
                if "AR" not in comp.name and comp not in ignore:
                    name = comp.name
                    name = name.replace("_", "\n")

                    ax1.axvline(z, 0.12, color="k", linestyle="--")
                    ax2.axvline(z, color="k", linestyle="--")

                    ax1.text(z, -w_max, name, ha="center", va="center")

        for ax in axs:
            ax.grid(True)
            ax.set_xlim(0, None)

        if w_scale is None:
            ax1.set_ylabel("Beam size [m]")
        else:
            ax1.set_ylabel("Beam size [{}m]".format(SI_LABEL[w_scale]))

        ax1.set_xlabel("Distance [m]")
        ax2.set_ylabel("Gouy phase\naccumulation[deg]")
        ax2.set_xlabel("Distance [m]")
        ax2.set_ylim(0, g_max)

        plt.subplots_adjust(wspace=0, hspace=0)

        if filename is not None:
            plt.savefig(filename)
        if show:
            plt.show()

        return fig, axs
