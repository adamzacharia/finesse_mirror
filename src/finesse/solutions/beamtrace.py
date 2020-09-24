"""
Output data structure for non-utility beam trace executions.
"""

from collections import OrderedDict, namedtuple

import numpy as np

from finesse.components import Cavity
from finesse.components.general import Connector
from finesse.components.node import Port, OpticalNode
from finesse.element import evaluate, Symbol
from finesse.solutions.base import BaseSolution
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

    def eval(self):
        """Evaluate the symbolic ABCD matrix.

        Computes the numeric form of the ABCD matrix using
        the ``eval`` method of each parameter reference.

        Returns
        -------
        out : :class:`numpy.ndarray`
            A numeric matrix for the evaluated ABCD.
        """
        if not self.symbolic:
            return self.M

        return evaluate(self.M)


class PropagationSolution(BaseSolution):
    """Solution representation of a call to :func:`finesse.tracing.tools.propagate_beam`.

    This class contains useful attributes and methods for accessing properties of the
    beam that was propagated through the path specified by the above function call. If
    this propagation call was symbolic then each property returned from this class will
    also be symbolic - evaluate these using the ``eval`` method of the symbolic expression.

    Parameters
    ----------
    name : str
        Name of solution object.

    node_info : dict
        Dictionary of node beam parameter and ABCD matrix info.

    comp_info : dict
        Dictionary of component beam parameter and accumulated Gouy phase data.
    """

    def __init__(self, name, node_info, comp_info, symbolic):
        super().__init__(name)
        self.node_info = node_info
        self.comp_info = comp_info
        self.__symbolic = symbolic

        self.total_acc_gouy = 0
        for info in comp_info.values():
            self.total_acc_gouy += info.get("acc_gouy", 0)

        self.empty = False

    def __get_model(self):
        nodes = list(self.node_info.keys())
        if not nodes:
            return None

        return nodes[0]._model

    def __get_component(self, x):
        if isinstance(x, str):
            name = x
            model = self.__get_model()
            if model is None:
                raise RuntimeError("Empty propagationSolution - no path traversed!")

            x = model.elements.get(name)
            if x is None:
                raise ValueError(f"No component of name {name} exists in the model")

        if not isinstance(x, Connector):
            raise TypeError(
                "Invalid type for component. Expected Connector " f"but got {type(x)}"
            )

        if x not in self.comp_info:
            raise ValueError(
                f"No component of name {x.name} exists in the propagated path"
            )

        return x

    @property
    def symbolic(self):
        return self.__symbolic

    @property
    def start_node(self):
        """The starting node of the propagation."""
        nodes = list(self.node_info.keys())
        if not nodes:
            return None

        return nodes[0]

    @property
    def end_node(self):
        """The final node of the propagation."""
        nodes = list(self.node_info.keys())
        if not nodes:
            return None

        return nodes[-1]

    @property
    def spaces(self):
        """A list of all spaces traversed, in order."""
        space_entries = dict(
            filter(lambda x: "acc_gouy" in x[1], self.comp_info.items())
        )
        return list(space_entries.keys())

    @property
    def path_length(self):
        """The optical path length of the traversed path."""
        nodes = list(self.node_info.keys())
        if not nodes:
            return 0

        return self.node_info[nodes[-1]]["z"]

    @property
    def beamsizes(self):
        """Dictionary of node to beam size mappings."""
        return {node: info["q"].w for node, info in self.node_info.items()}

    @property
    def ws(self):
        """Identical to :attr:`PropagationSolution.beamsizes`"""
        return self.beamsizes

    @property
    def waistpositions(self):
        """Dictionary of node to waist position (as measured from node) mappings."""
        return {node: info["q"].z for node, info in self.node_info.items()}

    @property
    def z0s(self):
        """Identical to :attr:`PropagationSolution.waistpositions`"""
        return self.waistpositions

    @property
    def qs(self):
        """Dictionary of node to beam parameter mappings."""
        return {node: info["q"] for node, info in self.node_info.items()}

    @property
    def full_ABCD(self):
        """The full, composite ABCD matrix from the start to the end of the path."""
        last_node_info = list(self.node_info.values())[-1]
        return last_node_info["ABCD"]

    def acc_gouy(self, *args):
        """Accumulated Gouy phase over a sequence of spaces."""
        agouy = 0
        model = self.__get_model()
        if model is None:
            return agouy

        for space in args:
            if isinstance(space, str):
                space = model.elements.get(space)

            agouy += self.comp_info[space]["acc_gouy"]
        return agouy

    def acc_gouy_up_to(self, point):
        """Accumulated Gouy phase up to a `point` in the traversed path.

        Parameters
        ----------
        point : :class:`.OpticalNode` or :class:`.Connector` or str
            A node, component or name of component up to which to compute
            the accumulated Gouy phase.
        """

        if isinstance(point, OpticalNode):
            point = point.component

        point = self.__get_component(point)

        agouy = 0
        for comp, info in self.comp_info.items():
            if comp == point:
                break

            agouy += info.get("acc_gouy", 0)
        return agouy

    def q(self, at, which=None):
        """Beam parameter at a given location of the path."""
        if isinstance(at, OpticalNode):
            q = self.node_info[at]["q"]
        elif isinstance(at, Connector) or isinstance(at, str):
            at = self.__get_component(at)

            if which is None:
                if len(self.comp_info[at]) == 1:
                    key = list(self.comp_info[at].keys())[0]
                    q = self.comp_info[at][key]
                else:
                    q = self.comp_info[at]

            elif isinstance(which, str):
                if which.casefold() == "in":
                    nodes = self.comp_info[at].keys()
                    in_node = list(filter(lambda n: n.is_input, nodes))
                    if not in_node:
                        raise ValueError(
                            f"No input node entry of component {at.name} exists"
                        )
                    q = self.comp_info[at][in_node[0]]
                elif which.casefold() == "out":
                    nodes = self.comp_info[at].keys()
                    in_node = list(filter(lambda n: not n.is_input, nodes))
                    if not in_node:
                        raise ValueError(
                            f"No output node entry of component {at.name} exists"
                        )
                    q = self.comp_info[at][in_node[0]]
                else:
                    raise ValueError(
                        "Invalid string value for argument which. Expected 'in' or "
                        f"'out' but got {which}"
                    )

            else:
                raise ValueError(
                    f"Invalid value and type for argument which. Expected 'in' or "
                    f"'out' but got {which}"
                )
        else:
            raise TypeError(f"Invalid type for at: {at}")

        return q

    def beamsize(self, at, which=None):
        """Beam radius at a given location of the path."""
        q_ = self.q(at, which=which)
        # Both nodes present, so return dict of beamsizes for each
        if isinstance(q_, dict):
            return {node: q.w for node, q in q_.items()}

        return q_.w

    def w(self, at, which=None):
        """Identical to :meth:`PropagationSolution.beamsize`"""
        return self.beamsize(at, which=which)

    def waistsize(self, at, which=None):
        """Waist radius as measured from a given location of the path."""
        q_ = self.q(at, which=which)
        # Both nodes present, so return dict of beamsizes for each
        if isinstance(q_, dict):
            return {node: q.w0 for node, q in q_.items()}

        return q_.w0

    def w0(self, at, which=None):
        """Identical to :meth:`PropagationSolution.waistsize`"""
        return self.waistsize(at, which=which)

    def waistpos(self, from_point, which=None):
        """Waist position as measured at `from_point`."""
        q_ = self.q(from_point, which=which)
        if isinstance(q_, dict):
            return {node: q.z for node, q in q_.items()}

        return q_.z

    def z0(self, from_point, which=None):
        """Identical to :meth:`PropagationSolution.waistpos`"""
        return self.waistpos(from_point, which=which)

    def __getitem__(self, key):
        if isinstance(key, OpticalNode):
            return self.node_info[key]

        if isinstance(key, Connector) or isinstance(key, str):
            key = self.__get_component(key)
            return self.comp_info[key]

        raise TypeError(f"Invalid type for key: {key}")

    def make_table(self, tablefmt="fancy_grid", subs=None):
        """Construct a table showing the beam properties at each node.

        Parameters
        ----------
        tablefmt : str, optional; default: "fancy_grid"
            The plain-text table format to pass to tabulate.

        subs : dict, optional
            A dictionary of model parameter to value substitutions
            to pass to the ``eval`` methods of symbolic expressions.

            If this solution object is not symbolic then this argument
            is ignored.

        Returns
        -------
        table : str
            The table as a string.
        """
        from tabulate import tabulate

        table = []
        headers = [
            "Name",
            "z [m]",
            "w0 [mm]",
            "zr [m]",
            "Beam radius [mm]",
            "RoC [m]",
            "Acc. Gouy [deg]",
            "q",
        ]

        format_q = lambda q: f"{q.real:.3f} + {q.imag:.3f}j"

        agouy = 0
        for node, info in self.node_info.items():
            name = node.full_name
            z = self.__eval_z_for_display(info, subs=subs)
            q = self.__eval_q_for_display(info, subs=subs)

            w0 = q.w0 / 1e-3
            zr = q.zr
            w = q.w / 1e-3
            Rc = q.Rc

            if node.is_input:  # accumulate the Gouy phase
                space_info = self.comp_info.get(node.space)
                if space_info:
                    agouy += space_info.get("acc_gouy", 0)

            table.append([name, z, w0, zr, w, Rc, agouy, format_q(q)])

        return tabulate(table, headers, tablefmt=tablefmt)

    def __str__(self):
        return self.make_table()

    def print(self):
        """Print the propagated beam properties at each node in a table format."""
        print(str(self))

    def __eval_z_for_display(self, info, subs=None):
        z = info["z"]
        if self.symbolic and isinstance(z, Symbol):
            if subs is not None:
                if not isinstance(subs, dict):
                    raise TypeError("Expected argument subs to be of type dict")

                if any(is_iterable(arg) for arg in subs.values()):
                    raise ValueError(
                        "Parameter substitutions for plotting / printing must "
                        "not use arrays of values."
                    )
            z = z.eval(subs=subs)

        return z

    def __eval_q_for_display(self, info, subs=None):
        q = info["q"]
        if self.symbolic and q.symbolic:
            if subs is not None:
                if not isinstance(subs, dict):
                    raise TypeError("Expected argument subs to be of type dict")

                if any(is_iterable(arg) for arg in subs.values()):
                    raise ValueError(
                        "Parameter substitutions for plotting / printing must "
                        "not use arrays of values."
                    )
            q = q.eval(subs=subs)

        return q

    def __eval_L_for_display(self, space, subs=None):
        if self.symbolic:
            if subs is not None:
                if not isinstance(subs, dict):
                    raise TypeError("Expected argument subs to be of type dict")

                if any(is_iterable(arg) for arg in subs.values()):
                    raise ValueError(
                        "Parameter substitutions for plotting / printing must "
                        "not use arrays of values."
                    )
            L = space.L.ref.eval(subs=subs)
        else:
            L = space.L.value

        return L

    def plot_beamsizes(
        self, filename=None, show=True, ignore=None, npts=1000, subs=None
    ):
        """Plot the beam sizes over the propagated path.

        The locations of each component will be marked on the figure, unless the
        component is in `ignore`.

        Parameters
        ----------
        filename : str, optional
            Name of a file to save the figure to.

        show : bool, optional; default: True
            Whether to show the figure.

        ignore : component, sequence of, optional
            A component or sequence of components to ignore when
            making markers.

        npts : int, optional; default: 1000
            Number of points to use for computing beam sizes over spaces.

        subs : dict, optional
            A dictionary of model parameter to value substitutions
            to pass to the ``eval`` methods of symbolic expressions.

            If this solution object is not symbolic then this argument
            is ignored.

        Returns
        -------
        fig : Figure
            Handle to the figure.

        ax : Axis
            Handle to the axis.
        """
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots()

        w_max = 0
        for node, info in self.node_info.items():
            if not node.is_input:
                z = self.__eval_z_for_display(info, subs=subs)
                q = self.__eval_q_for_display(info, subs=subs)
                # Make array of values from [0, space_length]
                L = self.__eval_L_for_display(node.space, subs=subs)
                intra_zs = np.linspace(0, L, npts)

                # Compute the beamsize over the next space
                ws = q.beamsize(q.z + intra_zs) / 1e-3
                w_max = max(w_max, ws.max())

                ax.fill_between(z + intra_zs, ws, -ws, color="r")

        if ignore is None:
            ignore = []
        if not is_iterable(ignore):
            ignore = [ignore]

        for node, info in self.node_info.items():
            if node.is_input:
                z = self.__eval_z_for_display(info, subs=subs)

                comp = node.component
                if "AR" not in comp.name and comp not in ignore:
                    name = comp.name
                    name = name.replace("_", "\n")

                    ax.axvline(z, 0.12, color="k", linestyle="--")
                    ax.text(z, -w_max, name, ha="center", va="center")

        ax.set_xlim(0, None)
        ax.set_ylabel("Beam size [mm]")
        ax.set_xlabel("Distance [m]")

        if filename is not None:
            fig.savefig(filename)
        if show:
            plt.show()

        return fig, ax

    def plot_acc_gouy(
        self, filename=None, show=True, ignore=None, npts=1000, subs=None
    ):
        """Plot the accumulated Gouy phases over the propagated path.

        The locations of each component will be marked on the figure, unless the
        component is in `ignore`.

        Parameters
        ----------
        filename : str, optional
            Name of a file to save the figure to.

        show : bool, optional; default: True
            Whether to show the figure.

        ignore : component, sequence of, optional
            A component or sequence of components to ignore when
            making markers.

        npts : int, optional; default: 1000
            Number of points to use for computing Gouy phases over spaces.

        subs : dict, optional
            A dictionary of model parameter to value substitutions
            to pass to the ``eval`` methods of symbolic expressions.

            If this solution object is not symbolic then this argument
            is ignored.

        Returns
        -------
        fig : Figure
            Handle to the figure.

        ax : Axis
            Handle to the axis.
        """
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots()

        gouy_max = 0
        prev_acc_gouy = 0
        for node, info in self.node_info.items():
            if not node.is_input:
                z = self.__eval_z_for_display(info, subs=subs)
                q = self.__eval_q_for_display(info, subs=subs)
                # Make array of values from [0, space_length]
                L = self.__eval_L_for_display(node.space, subs=subs)
                intra_zs = np.linspace(0, L, npts)
                # Plotting accumulated Gouy so need to compute:
                #  - Array of Gouy phases over the output node to the next (input) node
                #  - minus the Gouy phase at the output node (to normalise)...
                gouy = np.degrees(q.gouy(q.z + intra_zs)) - np.degrees(q.gouy())
                # ... then add the previous accumulated Gouy phase for continuity
                gouy += prev_acc_gouy
                prev_acc_gouy = gouy[-1]
                gouy_max = max(gouy_max, gouy.max())

                ax.plot(z + intra_zs, gouy)

        if ignore is None:
            ignore = []
        if not is_iterable(ignore):
            ignore = [ignore]

        for node, info in self.node_info.items():
            if node.is_input:
                z = self.__eval_z_for_display(info, subs=subs)

                comp = node.component
                if "AR" not in comp.name and comp not in ignore:
                    name = comp.name
                    name = name.replace("_", "\n")

                    ax.axvline(z, 0.12, color="k", linestyle="--")
                    ax.text(z, 0, name, ha="center", va="center")

        ax.set_xlim(0, None)
        ax.set_ylim(0, gouy_max)
        ax.set_ylabel("Gouy phase\naccumulation [deg]")
        ax.set_xlabel("Distance [m]")

        if filename is not None:
            fig.savefig(filename)
        if show:
            plt.show()

        return fig, ax

    def plot(self, filename=None, show=True, ignore=None, npts=1000, subs=None):
        """Plot the beam sizes and accumulated Gouy phases over the propagated path.

        The locations of each component will be marked on the figure, unless the
        component is in `ignore`.

        Parameters
        ----------
        filename : str, optional
            Name of a file to save the figure to.

        show : bool, optional; default: True
            Whether to show the figure.

        ignore : component, sequence of, optional
            A component or sequence of components to ignore when
            making markers.

        npts : int, optional; default: 1000
            Number of points to use for computing beam sizes and
            Gouy phases over spaces.

        subs : dict, optional
            A dictionary of model parameter to value substitutions
            to pass to the ``eval`` methods of symbolic expressions.

            If this solution object is not symbolic then this argument
            is ignored.

        Returns
        -------
        fig : Figure
            Handle to the figure.

        axs : Beam size Axis, Gouy phase Axis
            The two axis handles.
        """
        import matplotlib.pyplot as plt

        fig, axs = plt.subplots(2, 1, sharex=True)
        ax_w, ax_g = axs

        w_max = 0
        gouy_max = 0
        prev_acc_gouy = 0
        for node, info in self.node_info.items():
            if not node.is_input:
                z = self.__eval_z_for_display(info, subs=subs)
                q = self.__eval_q_for_display(info, subs=subs)
                # Make array of values from [0, space_length]
                L = self.__eval_L_for_display(node.space, subs=subs)
                intra_zs = np.linspace(0, L, npts)
                # Plotting accumulated Gouy so need to compute:
                #  - array of Gouy phases from the output node to the next (input) node
                #  - minus the Gouy phase at the output node (to get the accumulated
                #    Gouy phase over this space)...
                gouy = np.degrees(q.gouy(q.z + intra_zs)) - np.degrees(q.gouy())
                # ... then add the previous accumulated Gouy phase for continuity
                gouy += prev_acc_gouy
                prev_acc_gouy = gouy[-1]
                gouy_max = max(gouy_max, gouy.max())

                # Compute the beamsize over the next space
                ws = q.beamsize(q.z + intra_zs) / 1e-3
                w_max = max(w_max, ws.max())

                ax_w.fill_between(z + intra_zs, ws, -ws, color="r")
                ax_g.plot(z + intra_zs, gouy)

        if ignore is None:
            ignore = []
        if not is_iterable(ignore):
            ignore = [ignore]

        for node, info in self.node_info.items():
            if node.is_input:
                z = self.__eval_z_for_display(info, subs=subs)

                comp = node.component
                if "AR" not in comp.name and comp not in ignore:
                    name = comp.name
                    name = name.replace("_", "\n")

                    ax_w.axvline(z, 0.12, color="k", linestyle="--")
                    ax_g.axvline(z, color="k", linestyle="--")

                    ax_w.text(z, -w_max, name, ha="center", va="center")

        for ax in axs:
            ax.set_xlim(0, None)

        ax_g.set_ylim(0, gouy_max)
        ax_w.set_ylabel("Beam size [mm]")
        ax_g.set_ylabel("Gouy phase\naccumulation [deg]")
        ax_g.set_xlabel("Distance [m]")

        plt.subplots_adjust(wspace=0, hspace=0)

        if filename is not None:
            fig.savefig(filename)
        if show:
            plt.show()

        return fig, axs

    def animate(self, subs, show=True, ignore=None, npts=200, blit=True, interval=200):
        """Animate the beam size and accumulated Gouy phase over
        the substitution parameters in `subs`.

        At least one model parameter substitution in `subs` must be
        array-like - this will then be the animation axis. If more than
        one are array-like then each array must be the same size - the
        substitutions will then be carried out simulatenously.

        Parameters
        ----------
        subs : dict
            Dictionary of model parameter substitutions. At least one entry
            must be array-like such than animation can be performed over this
            axis.

            If multiple substitutions are arrays then they must all be the same
            size.

        show : bool, optional; default: True
            Whether to show the resulting animation.

        ignore : component, sequence of, optional
            A component or sequence of components to ignore when
            making markers.

        npts : int, optional; default: 200
            Number of points to use for computing beam sizes and
            Gouy phases over spaces.

        blit : bool, optional; default: True
            Whether blitting is used to optimize drawing.

        internal : int, optional; default: 200
            Delay between frames in milliseconds.

        Returns
        -------
        fig : Figure
            Handle to the figure.

        axs : Beam size Axis, Gouy phase Axis
            The two axis handles.

        an : FuncAnimation
            Handle to the animation.
        """
        import matplotlib.pyplot as plt
        import matplotlib.animation as animation

        if not self.symbolic:
            raise RuntimeError(
                "Animation is only applicable to symbolic PropagationSolution objects"
            )

        anim_params = dict(filter(lambda x: is_iterable(x[1]), subs.items()))
        if not anim_params:
            raise ValueError("Expected at least one array-like substitution in subs.")
        N = len(list(anim_params.values())[0])
        if any(len(arr) != N for arr in anim_params.values()):
            raise ValueError("Lengths of all array-like substitutions must be equal.")

        # Dictionary of singular value substitutions to use at each animation point
        isubs = {}

        static_params = dict(filter(lambda x: not is_iterable(x[1]), subs.items()))
        # Set fixed parameter substitutions
        for param, value in static_params.items():
            isubs[param] = value

        if ignore is None:
            ignore = []
        if not is_iterable(ignore):
            ignore = [ignore]

        # Data dictionaries storing arrays of propagated distances, beamsizes
        # accumulated Gouy phases and component positions at each node
        # for each animation point
        node_xdata = {}
        node_ydata_ws = {}
        node_ydata_gs = {}
        comp_positions = {}
        for node in self.node_info:
            if not node.is_input:
                node_xdata[node] = np.zeros((N, npts))
                node_ydata_ws[node] = np.zeros((N, npts))
                node_ydata_gs[node] = np.zeros((N, npts))
            else:
                comp = node.component
                if "AR" not in comp.name and comp not in ignore:
                    comp_positions[node] = np.ma.zeros(N)

        gouy_max = 0
        w_max = 0
        for i in range(N):
            # Update animation parameters
            for param, array in anim_params.items():
                isubs[param] = array[i]

            prev_acc_gouy = 0
            for node, info in self.node_info.items():
                if not node.is_input:
                    z = self.__eval_z_for_display(info, subs=isubs)
                    q = self.__eval_q_for_display(info, subs=isubs)
                    # Make array of values from [0, space_length]
                    L = self.__eval_L_for_display(node.space, subs=isubs)
                    intra_zs = np.linspace(0, L, npts)

                    # Compute the beamsize over the next space
                    ws = q.beamsize(q.z + intra_zs) / 1e-3
                    w_max = max(w_max, ws.max())

                    # Plotting accumulated Gouy so need to compute:
                    #  - Array of Gouy phases over the output node to the next (input) node
                    #  - minus the Gouy phase at the output node (to normalise)...
                    gouy = np.degrees(q.gouy(q.z + intra_zs)) - np.degrees(q.gouy())
                    # ... then add the previous accumulated Gouy phase for continuity
                    gouy += prev_acc_gouy
                    prev_acc_gouy = gouy[-1]
                    gouy_max = max(gouy_max, gouy.max())

                    node_xdata[node][i][:] = z + intra_zs
                    node_ydata_ws[node][i][:] = ws
                    node_ydata_gs[node][i][:] = gouy
                else:
                    if node in comp_positions:
                        comp_positions[node][i] = self.__eval_z_for_display(
                            info, subs=isubs
                        )

        fig, axs = plt.subplots(2, 1, sharex=True)
        ax_w, ax_g = axs

        collections = []
        for xdata, ydata in zip(node_xdata.values(), node_ydata_ws.values()):
            collections.append(
                ax_w.fill_between(xdata[0], ydata[0], -ydata[0], color="r")
            )

        lines = []
        for _ in node_ydata_gs:
            (line,) = ax_g.plot([], [])
            lines.append(line)
        Nsegs = len(lines)

        comp_name_texts = []
        for node, zs in comp_positions.items():
            line1 = ax_w.axvline(zs[0], 0.12, color="k", linestyle="--")
            line2 = ax_g.axvline(zs[0], color="k", linestyle="--")
            lines.append(line1)
            lines.append(line2)

            ct = ax_w.text(zs[0], -w_max, node.component.name, ha="center", va="center")
            comp_name_texts.append(ct)

        anim_txt_former = lambda k: "\n".join(
            f"{p.component.name} {p.name} = {v[k]:.2f} {p.units}"
            for p, v in anim_params.items()
        )
        anim_text = ax_g.text(
            0.15, 0.9, "", ha="center", va="center", transform=ax_g.transAxes,
        )

        ax_w.set_ylabel("Beam size [mm]")
        ax_g.set_ylim(0, gouy_max)
        ax_g.set_ylabel("Gouy phase\naccumulation [deg]")
        ax_g.set_xlabel("Distance [m]")

        def animate(frame_index):
            max_x = 0
            for coll, xdata, ydata_w in zip(
                collections, node_xdata.values(), node_ydata_ws.values(),
            ):
                dummy_coll = ax_w.fill_between(
                    xdata[frame_index],
                    ydata_w[frame_index],
                    -ydata_w[frame_index],
                    color="r",
                )
                ax_w.collections.clear()
                dummy_path = dummy_coll.get_paths()[0]
                path = coll.get_paths()[0]
                path.vertices[:, 0] = dummy_path.vertices[:, 0]
                path.vertices[:, 1] = dummy_path.vertices[:, 1]

            for line, xdata, ydata_g in zip(
                lines[:Nsegs], node_xdata.values(), node_ydata_gs.values(),
            ):
                line.set_xdata(xdata[frame_index])
                line.set_ydata(ydata_g[frame_index])

                max_x = max(max_x, xdata.max())

            for j, zs in zip(range(Nsegs, len(lines), 2), comp_positions.values()):
                line1 = lines[j]
                line2 = lines[j + 1]
                line1.set_xdata(zs[frame_index])
                line2.set_xdata(zs[frame_index])

            for ctname_txt, zs in zip(comp_name_texts, comp_positions.values()):
                ctname_txt.set_x(zs[frame_index])

            anim_text.set_text(anim_txt_former(frame_index))
            ax_w.set_xlim(0, max_x)
            ax_g.set_xlim(0, max_x)

            return (
                lines + collections + comp_name_texts + [anim_text,]
            )

        an = animation.FuncAnimation(
            fig, animate, frames=N, blit=blit, interval=interval
        )

        if show:
            plt.show()

        return fig, axs, an


class SimulationTraceSolution(BaseSolution):
    """Trace solution for a simulation."""

    def __init__(self, name, data):
        super().__init__(name)
        self._data = data

        self.empty = False  # tree drawing fill circle

    def items(self):
        return self._data.items()

    def values(self):
        return self._data.values()

    def keys(self):
        return self._data.keys()

    @property
    def data(self):
        return self._data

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
        this method returning qx and qy for that specific node, *or* it can be an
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
                + ": \x1b[0;32;40m["
                + self.__str_q(node=ltree.node)
                + "]\x1b[0m"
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
                + ": \x1b[0;32;40m["
                + self.__str_q(node=rtree.node)
                + "]\x1b[0m"
            )
            self.__draw_tree(rtree, lpad + pad, lines)

    def __str__(self):
        all_trees = ""

        cav_info = lambda cav: f"({self.__str_q(q=cav.q)}, g = {cav.g})"

        nodes = list(self._data.keys())
        if not nodes:
            return all_trees
        trace_forest = nodes[0]._model._trace_forest

        for tree in trace_forest.forest:
            lines = [
                "    "
                + "o"
                + " "
                + tree.node.full_name
                + ": \x1b[0;32;40m["
                + self.__str_q(node=tree.node)
                + "]\x1b[0m"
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

    def print(self):
        print(str(self))
