"""
Beam traces used by models and simulations for setting
beam parameters at nodes of a :class:`.Model`.
"""

# from functools import reduce
import logging

import numpy as np

from finesse.components import Beamsplitter, Space
from finesse.components.general import InteractionType, Surface

from finesse.enums import BeamParamSetState, TraceType
from finesse.exceptions import TotalReflectionError, BeamTraceException
from finesse.gaussian import BeamParam, transform_beam_param
from finesse.paths import OpticalPath
from finesse.solutions import TraceDataEntry, UtilityTraceSolution

from finesse.utilities import refractive_index
from finesse.utilities.maths import multiply_abcd_sequence


LOGGER = logging.getLogger(__name__)


class Tracer:
    """Object handling any type of tracing to be performed on a model or components of a model.

    This includes the beam tracing required for HOM simulations and utility beam traces with custom
    input beam parameters; as well as computations such as round-trip ABCD matrices for
    :class:`.Cavity` objects.

    Parameters
    ----------
    model : :class:`.Model`
        The model to be associated with the tracer.
    """

    def __init__(self, model):
        self.__model = model
        self.__identity = np.array([[1.0, 0.0], [0.0, 1.0]])

    def run(self, trace_type, solution_name="utility_trace", **kwargs):
        """Runs a tracing algorithm given by the `trace_type` parameter used, see
        :class:`.TraceType` for the options available.

        .. note::

            The `kwargs` that can be passed to this method depend upon the type of trace
            being performed. Below are shown the lists of accepted keyword arguments for
            each `trace_type` used. **Note that these are given for development information,
            the use of these arguments is largely an implementation detail.**

            .. rubric:: ``TraceType.SIMULATION``

            Compulsory arguments:

            * `current` (current optical node in the trace)
            * `trace_results` (an ordered dictionary storing the results of a beam trace so far)

            Optional arguments:

            * `traced` -- a set of all the nodes traced so far
            * `traced_cavs` -- a set of all cavities traced so far
            * `branched_beamsplitters` -- a set of all the beam splitter instances
              on which all branch tracing has been accounted for - see :ref:`tracing_manual`
              for details
            * `from_user` -- a flag indicating whether the trace started from a node with
              :class:`.BeamParamSetState` as ``BeamParamSetState == BeamParamSetState.USER``
            * `from_cav` -- a reference to the :class:`.Cavity` from which the trace
              was started - if any
            * `set_symmetric` -- a flag indicating whether to set the :attr:`.OpticalNode.opposite`
              instance beam parameter to :math:`-q^*` where :math:`q` is the beam parameter of the
              current node

            .. rubric:: ``TraceType.UTILITY``

            Compulsory arguments:

            * `from_node` -- optical node from which to start trace
            * `to_node` -- optical node to trace to

            Optional arguments:

            * `via_node` -- optical node(s) that the trace must traverse through
            * `q_in` -- beam parameter value to use at the starting node
            * `datax` -- an empty ordered dictionary for storing utility beam trace data
              for tangential plane
            * `datay` -- an empty ordered dictionary for storing utility beam trace data
              for sagittal plane

            Note that `datax` and `datay` cannot both be `None`.

            .. rubric:: ``TraceType.ABCD``

            Compulsory arguments:

            * `from_node` -- optical node from which to start trace
            * `to_node` -- optical node to trace to

            Optional arguments:

            * `via_node` -- optical node(s) that the trace must traverse through

            .. rubric:: ``TraceType.RT_ABCD`` or ``TraceType.CAVPOWER``

            Compulsory arguments:

            * `cavity_path` -- the :attr:`.Cavity.path` instance.

        Parameters
        ----------
        trace_type : :class:`.TraceType`
            The type of tracing to perform.

        **kwargs
            The parameters passed as keyword arguments are dependent upon the `trace_type`
            used. See the note above for details.
        """
        self.solution_name = solution_name

        if trace_type == TraceType.SIMULATION:
            current = kwargs.get("current")
            if current is None:
                raise TypeError("Argument: 'current' node must be specified.")

            trace_results = kwargs.get("trace_results")
            if not isinstance(trace_results, dict):
                raise TypeError("Argument: 'trace_results' dict must be specified.")

            traced = kwargs.get("traced", set())
            branched_beamsplitters = kwargs.get("branched_beamsplitters", set())
            from_user = kwargs.get("from_user", False)
            set_symmetric = kwargs.get("set_symmetric", True)

            self.__run_simtrace(
                current,
                trace_results,
                traced,
                branched_beamsplitters,
                from_user,
                set_symmetric,
            )

        elif trace_type == TraceType.CAVITY_INTERNAL:
            path = kwargs.get("path")

            if isinstance(path, OpticalPath):
                path = path.data

            trace_results = kwargs.get("trace_results")
            symmetric = kwargs.get("set_symmetric", True)

            self.__simtrace_step(path, trace_results, False, symmetric)

        elif trace_type == TraceType.UTILITY or trace_type == TraceType.ABCD:
            from_node = kwargs.get("from_node")
            to_node = kwargs.get("to_node")
            via_node = kwargs.get("via_node")
            path = kwargs.get("path")
            symbolic = kwargs.get("symbolic", False)

            if path is not None:
                if from_node is not None or to_node is not None or via_node is not None:
                    raise ValueError(
                        "Cannot specify both path and any of "
                        "(from_node, to_node, via_node)."
                    )
            else:
                if from_node is None or to_node is None:
                    raise ValueError(
                        "One of: path OR (from_node, to_node) must be specified."
                    )

                path = self.__model.path(from_node, to_node, via_node=via_node)

            if trace_type == TraceType.UTILITY:
                q_in = kwargs["q_in"]
                if not isinstance(q_in, BeamParam):
                    q_in = BeamParam(q=q_in, wavelength=self.__model.lambda0)

                datax = kwargs.get("datax")
                datay = kwargs.get("datay")

                return self.__run_utiltrace(path, q_in, datax, datay)

            elif trace_type == TraceType.ABCD:
                return self.__run_abcd(path.data, round_trip=False, symbolic=symbolic)

        # use the path already stored by Cavity instances rather
        # than recomputing it for RT ABCD and cavity power tracing
        elif trace_type == TraceType.RT_ABCD or trace_type == TraceType.CAVPOWER:
            path = kwargs.get("cavity_path")
            symbolic = kwargs.get("symbolic", False)

            if path is None:
                raise ValueError("Argument: 'cavity_path' must be specified.")

            if isinstance(path, OpticalPath):
                path = path.data

            if trace_type == TraceType.RT_ABCD:
                return self.__run_abcd(path, round_trip=True, symbolic=symbolic)
            if trace_type == TraceType.CAVPOWER:
                return self.__run_cavpower(path, symbolic=symbolic)

    def __run_abcd(self, path, round_trip=False, symbolic=False):
        """Runs a round-trip ABCD matrix trace - to be used
        by instances of :class:`.Cavity`.

        Returns
        -------
        out : tuple of :class:`numpy.ndarray`
            The round-trip ABCD matrices in both directions.
        """
        reflection_transform = np.array([[-1.0, 0.0], [0.0, -1.0]])

        N = len(path)
        if not round_trip:
            N -= 1

        dtype = object if symbolic else np.float64
        ms_x = np.zeros((N, 2, 2), dtype=dtype)
        ms_x[:] = np.eye(2, dtype=dtype)
        ms_y = np.zeros((N, 2, 2), dtype=dtype)
        ms_y[:] = np.eye(2, dtype=dtype)

        for i, (curr_node, to_comp) in enumerate(path):
            if to_comp != path[-1][1]:
                next_node = path[i + 1][0]
            else:
                # at final component => set next_node to first in path
                # to compute our final reflection matrix for round-trip
                if round_trip:
                    next_node = path[0][0]
                else:
                    break

            Mabcd_x = to_comp.ABCD(
                curr_node, next_node, direction="x", symbolic=symbolic
            )

            # co-ordinate system transformation on reflection due
            # to rotation around vertical axis (inversion)
            if isinstance(to_comp, Surface):
                if (
                    to_comp.interaction_type(curr_node, next_node)
                    == InteractionType.REFLECTION
                ):
                    Mabcd_x = np.dot(reflection_transform, Mabcd_x)

            Mabcd_y = to_comp.ABCD(
                curr_node, next_node, direction="y", symbolic=symbolic
            )

            ms_x[i] = Mabcd_x
            ms_y[i] = Mabcd_y

        ms_x = np.flip(ms_x, axis=0)
        ms_y = np.flip(ms_y, axis=0)

        if symbolic:
            return ms_x, ms_y

        return multiply_abcd_sequence(ms_x), multiply_abcd_sequence(ms_y)

    def __run_cavpower(self, path, symbolic=False):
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
                next_node = path[i + 1][0]
            if isinstance(to_comp, Surface):
                if (
                    to_comp.interaction_type(curr_node, next_node)
                    == InteractionType.REFLECTION
                ):
                    if symbolic:
                        cav_power *= to_comp.R.ref
                    else:
                        cav_power *= to_comp.R
                else:
                    if symbolic:
                        cav_power *= to_comp.T.ref
                    else:
                        cav_power *= to_comp.T
        return cav_power

    def __gauss_encountered(self, optical_network, current, nxt, trace_results):
        """Auxiliary method of __run_simtrace. Ensures that both ends of a space
        are mode-matched during a beam trace by stopping the current trace branch
        if a gauss command node is encountered in the successors of nxt.

        Returns the node where the gauss command was encountered (if any) or None
        if no gauss was encoutered."""
        if not nxt.is_input and nxt not in trace_results:
            for n_name in optical_network.successors(nxt.full_name):
                n = self.__model.network.nodes[n_name]["weakref"]()
                rev_n = n.opposite
                if (
                    n in trace_results
                    and trace_results[n].set_mode == BeamParamSetState.USER
                    and rev_n.full_name
                    not in optical_network.predecessors(current.full_name)
                ):
                    LOGGER.info(
                        "\t\tSuccessor node: %s of %s has a user-set beam parameter, "
                        "stopping this trace branch.",
                        n.full_name,
                        nxt.full_name,
                    )
                    return rev_n

        return None

    def __run_simtrace(
        self,
        current,
        trace_results,
        traced,
        branched_beamsplitters,
        from_user,
        set_symmetric,
    ):
        opt_network = self.__model.optical_network
        # successors stored as [(Node, is_branch_node)] where a branch
        # node indicates the trace from the port of a beamsplitter
        # which we otherwise cannot directly propagate to
        successors = [
            (self.__model.network.nodes[n]["weakref"](), False)
            for n in opt_network.successors(current.full_name)
        ]

        for node in successors:
            if node[0] in traced:  # stop repetitions
                successors.remove(node)

        if not successors:
            traced.add(current)
            return
        successors.reverse()  # want to do transmissions first

        LOGGER.info(
            "\tPropagating trace from %s with successors: %s",
            current.full_name,
            [succ[0].full_name for succ in successors],
        )

        # if current node is at a beam splitter then the beam needs to be propagated
        # along all branches - grab the branch that the beam cannot physically reach
        # from the current node and add it to successors for future tracing
        if (
            isinstance(current.component, Beamsplitter)
            and current.is_input
            and current.component not in branched_beamsplitters
        ):
            LOGGER.info(
                "\t\tBranching trace at beam splitter: %s", current.component.name
            )

            output_nodes = [
                n
                for n in current.component.optical_nodes
                if not n.is_input and n != current.opposite
            ]
            branch_nodes = list(
                set(output_nodes).difference([s[0] for s in successors])
            )

            for node in branch_nodes:  # erase already traced nodes from branch_nodes
                if node in traced:
                    branch_nodes.remove(node)

            if branch_nodes:
                LOGGER.info("\t\tFound branch node: %s", branch_nodes[0].full_name)

                successors.append((branch_nodes[0], True))
                branched_beamsplitters.add(current.component)

        for nxt, is_branch_node in successors:
            # now check to see if any nodes connected to the next node in successors
            # have been set with a gauss command - if so then stop this trace branch
            # and restart from that node (user traced qs take precedence)
            # -> note we only want to do this if nxt is an output node so that this
            #    check is only performed across a space rather than across any component
            g_node = self.__gauss_encountered(opt_network, current, nxt, trace_results)
            if g_node is not None:
                LOGGER.info(
                    "Tracing the beam from user-set beam parameter node %s",
                    g_node.full_name,
                )
                self.__run_simtrace(
                    g_node,
                    trace_results,
                    traced,
                    branched_beamsplitters=set(),
                    from_user=True,
                    set_symmetric=set_symmetric,
                )
                return

            # next node is a branch node so trace back from the beamsplitter port
            if is_branch_node:
                # branch node has now been traced from a different path so need to retrace
                if nxt in traced:
                    continue
                # reset current to one of the previously traced nodes
                pre = [
                    self.__model.network.nodes[n]["weakref"]()
                    for n in list(opt_network.predecessors(nxt.full_name))
                ]
                current = pre[0]
                # if a previously traced node is traced from a user set one
                # then use this one preferentially
                for p in pre:
                    if trace_results[p].set_mode == BeamParamSetState.USER_TRACED:
                        current = p
                        break

            # now compute the ABCD transformations and fill tracer.out accordingly
            self.__simtrace_step(
                path=self.__model.path(current, nxt).data,
                data=trace_results,
                from_user=from_user,
                set_symmetric=set_symmetric,
            )

            traced.add(current)
            self.__run_simtrace(
                nxt,
                trace_results,
                traced,
                branched_beamsplitters,
                from_user,
                set_symmetric,
            )

    def __simtrace_step(self, path, data, from_user, set_symmetric):
        """Auxiliary method of simulation type traces. Iterates through the given path
        and propagates the beam parameter from start to finish using the ABCD matrices
        of the components encountered.
        """
        for i, (curr_node, to_comp) in enumerate(path):
            if to_comp != path[-1][1]:
                next_node = path[i + 1][0]
                try:
                    Mabcd_x = to_comp.ABCD(curr_node, next_node, direction="x")
                    Mabcd_y = to_comp.ABCD(curr_node, next_node, direction="y")
                except TotalReflectionError as ex:
                    msg = f"""Bug detected in beam tracing!

                    {str(ex)}
                    """.strip()

                    raise BeamTraceException(msg)
            else:
                next_node = curr_node
                Mabcd_x = self.__identity
                Mabcd_y = self.__identity

            if (
                next_node in data
                and data[next_node].qx is not None
                and data[next_node].qy is not None
            ):
                LOGGER.info(
                    "\t\tBeam parameter at node: %s already set, skipping.", next_node
                )
                continue

            # get the refractive indices of the spaces attached
            # to the current and next node
            nr1 = refractive_index(curr_node) or 1
            nr2 = refractive_index(next_node) or 1

            qx = transform_beam_param(Mabcd_x, data[curr_node].qx, nr1, nr2)
            qy = transform_beam_param(Mabcd_y, data[curr_node].qy, nr1, nr2)

            LOGGER.info(
                "\t\tSetting tangential beam parameter of %s ...", next_node.full_name
            )
            LOGGER.info("\t\t\t%s.qx =  %s", curr_node.full_name, data[curr_node].qx)
            LOGGER.info(
                "\t\t\tABCD_x at %s for coupling %s -> %s = %s",
                to_comp.name,
                curr_node.full_name,
                next_node.full_name,
                Mabcd_x.tolist(),
            )
            LOGGER.info("\t\t\tnr1 = %f, nr2 = %f", nr1, nr2)
            LOGGER.info("\t\t\tComputed %s.qx = %s", next_node.full_name, qx)

            LOGGER.info(
                "\t\tSetting sagittal beam parameter of %s ...", next_node.full_name
            )
            LOGGER.info("\t\t\t%s.qy =  %s", curr_node.full_name, data[curr_node].qy)
            LOGGER.info(
                "\t\t\tABCD_y at %s for coupling %s -> %s = %s",
                to_comp.name,
                curr_node.full_name,
                next_node.full_name,
                Mabcd_y.tolist(),
            )
            LOGGER.info("\t\t\tnr1 = %f, nr2 = %f", nr1, nr2)
            LOGGER.info("\t\t\tComputed %s.qy = %s", next_node.full_name, qy)

            q_set_mode = (
                BeamParamSetState.USER_TRACED if from_user else BeamParamSetState.AUTO
            )
            entry = TraceDataEntry(qx, qy, q_set_mode)
            data[next_node] = entry

            # FIXME (sjr) TEMPORARY - See BaseSimulation.update_beam_parameter note
            self._update_simulation_entry(next_node, entry)

            if set_symmetric:
                LOGGER.info(
                    "\t\tSetting %s beam parameters with -q*.",
                    next_node.opposite.full_name,
                )

                entry_opp = TraceDataEntry(qx.reverse(), qy.reverse(), q_set_mode)
                data[next_node.opposite] = entry_opp

                # FIXME (sjr) TEMPORARY - See BaseSimulation.update_beam_parameter note
                self._update_simulation_entry(next_node.opposite, entry_opp)

    def _update_simulation_entry(self, node, entry):
        if self.__model.is_built:
            if self.__model.last_trace is not None:
                prev_entry = self.__model.last_trace.get(node)
                if entry != prev_entry:
                    self.__model.carrier_simulation.update_beam_parameter(
                        node, entry.qx.q, entry.qy.q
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

        path_nodes = path.nodes_only
        path_comps = path.components_only

        if datax is not None:
            datax["nodes"] = path_nodes
            datax["components"] = path_comps
        if datay is not None:
            datay["nodes"] = path_nodes
            datay["components"] = path_comps

        for i, (curr_node, to_comp) in enumerate(path):
            if to_comp is None:
                break

            if to_comp != path_comps[-1]:
                next_node = path_nodes[i + 1]
                Mabcd_x = to_comp.ABCD(curr_node, next_node, direction="x")
                Mabcd_y = to_comp.ABCD(curr_node, next_node, direction="y")
            else:
                next_node = curr_node
                Mabcd_x = self.__identity
                Mabcd_y = self.__identity

            # get the refractive indices of the spaces attached
            # to the current and next node
            nr1 = refractive_index(curr_node) or 1
            nr2 = refractive_index(next_node) or 1

            qx_new = transform_beam_param(Mabcd_x, qs_x[-1], nr1, nr2)
            qy_new = transform_beam_param(Mabcd_y, qs_y[-1], nr1, nr2)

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

                if gouy_ref_x is None:
                    gouy_ref_x = gx[0]
                if gouy_ref_y is None:
                    gouy_ref_y = gy[0]

                _gouys_x = gouy_x + gx - gouy_ref_x
                _gouys_y = gouy_y + gy - gouy_ref_y

                if datax is not None:
                    datax[curr_node] = {"q": qs_x[-1], "z": L, "gouy": _gouys_x[0]}
                if datay is not None:
                    datay[curr_node] = {"q": qs_y[-1], "z": L, "gouy": _gouys_y[0]}

                L += to_comp.L
            else:
                if datax is not None:
                    datax[curr_node] = {"q": qs_x[-1], "L": L, "gouy": _gouys_x[-1]}
                if datay is not None:
                    datay[curr_node] = {"q": qs_y[-1], "L": L, "gouy": _gouys_y[-1]}

            if datax is not None:
                datax[to_comp] = {
                    "qin": qs_x[-1],
                    "qout": qx_new,
                    "z": L,
                    "gouy": _gouys_x[-1],
                    "gouy_i": gouy_x,
                    "gouy_ref": gouy_ref_x,
                    "is_space": isinstance(to_comp, Space),
                }
            if datay is not None:
                datay[to_comp] = {
                    "qin": qs_y[-1],
                    "qout": qy_new,
                    "z": L,
                    "gouy": _gouys_y[-1],
                    "gouy_i": gouy_y,
                    "gouy_ref": gouy_ref_y,
                    "is_space": isinstance(to_comp, Space),
                }

            qs_x.append(qx_new)
            qs_y.append(qy_new)

            if isinstance(to_comp, Space):
                if datax is not None:
                    datax[to_comp]["L"] = to_comp.L
                if datay is not None:
                    datay[to_comp]["L"] = to_comp.L

        if datax is not None:
            trace_x = UtilityTraceSolution(self.solution_name, datax, q_in, qx_new)

        if datay is not None:
            trace_y = UtilityTraceSolution(self.solution_name, datay, q_in, qy_new)

        if datax is not None and datay is not None:
            return trace_x, trace_y
        if datax is not None:
            return trace_x
        return trace_y
