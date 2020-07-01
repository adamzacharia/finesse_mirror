"""
Beam traces used by models and simulations for setting
beam parameters at nodes of a :class:`.Model`.
"""

# from functools import reduce
import logging
import numpy as np

from finesse.enums import TraceType
from finesse.gaussian import BeamParam, transform_beam_param
from finesse.paths import OpticalPath

from finesse.utilities import refractive_index
from finesse.utilities.maths import multiply_abcd_sequence


LOGGER = logging.getLogger(__name__)


# TODO (sjr) Want to work towards getting rid of this class, the tasks now
#            being performed here could be achieved with the TraceForest now
#            with some work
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

        if trace_type == TraceType.UTILITY or trace_type == TraceType.ABCD:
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
        from finesse.components.general import InteractionType
        from finesse.components.surface import Surface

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
        from finesse.components.general import InteractionType
        from finesse.components.surface import Surface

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

    def __run_utiltrace(self, path, q_in, datax, datay):
        """Runs a utility beam trace using a user-specified input
        beam parameter at a given node.
        """
        from finesse.components import Space
        from finesse.solutions import UtilityTraceSolution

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
