#cython: boundscheck=False, wraparound=False, initializedcheck=False

cimport cython

cimport numpy as np
import numpy as np

from finesse.cymath cimport complex_t
from finesse.cymath.math cimport degrees
from finesse.cymath.gaussbeam cimport (
    transform_q,
    overlap,
    abcd_multiply,
    sym_abcd_multiply,
    gouy,
)
from finesse.tracing.ctracer cimport (
    TraceTree,
    get_last_left_branch,
    refractive_index,
)

from finesse.components import Cavity
from finesse.gaussian import transform_beam_param, BeamParam
from finesse.paths import OpticalPath
from finesse.solutions import (
    ABCDSolution,
    PropagationSolution,
    AstigmatismSolution,
)

import logging


LOGGER = logging.getLogger(__name__)


### Composite ABCD matrices ###

def compute_abcd(
    from_node=None,
    to_node=None,
    via_node=None,
    path=None,
    unicode direction="x",
    bint symbolic=False,
    solution_name=None,
):
    """Computes the composite ABCD matrix through a given path.

    By setting the argument `symbolic` to true, this method will return a symbolic
    representation of the ABCD matrix rather than a numeric matrix.

    Parameters
    ----------
    from_node : :class:`.Node`
        Node to trace from.

    to_node : :class:`.Node`
        Node to trace to.

    via_node : :class:`.Node`, optional
        Optional node to trace via.

    path : :class:`.OpticalPath`, optional
        A pre-generated path to use (produced from a call to :meth:`.Model.path`).

    directon : str, optional; default: "x"
        Direction of ABCD matrix computation (can be 'x', for tangential plane,
        or 'y', for sagittal plane).

    symbolic : bool, optional; default: False
        Flag indicating whether to compute a symbolic ABCD matrix.

    Returns
    -------
    out : :class:`.ABCDSolution`
        ABCD matrix solution object between the specified nodes.
    """
    path = make_path(from_node, to_node, via_node, path)
    # Make a tree from the forward path...
    cdef TraceTree t_initial = TraceTree.from_path(path.nodes_only)
    # ... then get the last branch as full ABCD is
    #     computed from multiplying each ABCD upwards
    #     through the full tree (i.e. correct multiplication order)
    cdef TraceTree t = get_last_left_branch(t_initial)

    if symbolic:
        M = compute_symbolic_abcd(t, direction)
    else:
        M = compute_numeric_abcd(t, direction)

    if solution_name is None:
        with cython.wraparound(True):
            fn = path.nodes_only[0]
            tn = path.nodes_only[-1]

        solution_name = f"ABCD_{fn.full_name}_{tn.full_name}_{direction}"
        if symbolic:
            solution_name += "_sym"

    return ABCDSolution(solution_name, M, direction, symbolic)

cdef np.ndarray[double, ndim=2] compute_numeric_abcd(TraceTree last_branch, unicode direction):
    cdef:
        np.ndarray[double, ndim=2] M = np.eye(2)
        double[:, ::1] M_view = M

        bint is_x_plane = direction == "x"

        TraceTree t = last_branch.parent

    while t is not None:
        if is_x_plane:
            abcd_multiply(
                M_view, t.left_abcd_x, out=M_view,
                m2_refl_transform=t.is_left_surf_refl,
            )
        else:
            abcd_multiply(
                M_view, t.left_abcd_y, out=M_view,
            )

        t = t.parent

    return M

cdef np.ndarray[object, ndim=2] compute_symbolic_abcd(TraceTree last_branch, unicode direction):
    cdef:
        np.ndarray[object, ndim=2] M = np.eye(2, dtype=object)
        object[:, ::1] M_view = M

        bint is_x_plane = direction == "x"

        TraceTree t = last_branch.parent

    while t is not None:
        if is_x_plane:
            sym_abcd_multiply(
                M_view, t.sym_left_abcd_x, out=M_view,
                m2_refl_transform=t.is_left_surf_refl,
            )
        else:
            sym_abcd_multiply(
                M_view, t.sym_left_abcd_y, out=M_view,
            )

        t = t.parent

    return M

### Accumulated Gouy phases ###

def acc_gouy(
    from_node=None,
    to_node=None,
    via_node=None,
    path=None,
    q_in=None,
    unicode direction="x",
    bint symbolic=False,
    bint deg=True,
    **kwargs
):
    """Computes the accumulated Gouy phase along a specified path.

    By setting the argument `symbolic` to true, this method will return a symbolic
    representation of the accumulated Gouy phase rather than a number.

    If the argument `q_in` is not specified then this value will be determined
    from a call to :meth:`Model.beam_trace`. Arguments to this beam trace call can be
    passed via the `kwargs` of this method.

    Parameters
    ----------
    from_node : :class:`.Node`
        Node to trace from.

    to_node : :class:`.Node`
        Node to trace to.

    via_node : :class:`.Node`, optional
        Optional node to trace via.

    path : :class:`.OpticalPath`, optional
        A pre-generated path to use.

    q_in : :class:`.BeamParam`, complex, optional
        Beam parameter to use at starting node. If not specified then
        this will be determined from a beam trace. Note that, if specified,
        this can also be a symbolic beam parameter.

    direction : str, optional; default: "x"
        Plane of computation (can be 'x', 'y' or `None`).

    symbolic : bool, optional; default: False
        Flag determining whether to return a symbolic representation.

    degrees : bool, optional; default: True
        Flag determining whether to convert return value from radians to degrees.
    """
    path = make_path(from_node, to_node, via_node, path)
    cdef TraceTree t = TraceTree.from_path(path.nodes_only)

    q_in = make_input_q(q_in, t.node, direction, **kwargs)
    if q_in.wavelength != t.node._model.lambda0:
        LOGGER.warning(
            "In acc_gouy:\n"
            "    Wavelength of input beam parameter (%s m) not equal "
            "to wavelength of model associated with path (%s m).",
            q_in.wavelength,
            t.node._model.lambda0,
        )
    if q_in.symbolic and not symbolic:
        LOGGER.info(
            "In acc_gouy:\n"
            "    Specified q_in argument is symbolic, switching on "
            "symbolic Gouy phase accumulation."
        )
        symbolic = True

    if symbolic:
        return compute_symbolic_acc_gouy(t, q_in, direction, deg)

    return compute_numeric_acc_gouy(t, complex(q_in), direction, deg)

cdef double compute_numeric_acc_gouy(
    TraceTree t,
    complex_t q_in,
    unicode direction,
    bint deg=True,
):
    cdef:
        # Total accumulated Gouy phase
        double agouy = 0.0
        # Gouy phase at start, end of a space
        double gouy_start = 0.0
        double gouy_end = 0.0
        # Beam parameter at current node
        complex_t q = q_in

        bint is_x_plane = direction == "x"

    if t is None:
        return agouy

    if t.node.is_input:
        if t.left is None:
            return agouy

        if is_x_plane:
            q = transform_q(t.left_abcd_x, q, t.nr, t.left.nr)
        else:
            q = transform_q(t.left_abcd_y, q, t.nr, t.left.nr)

        t = t.left

    while t is not None:
        if t.node.is_input:
            gouy_end = gouy(q)

            agouy += gouy_end - gouy_start
        else:
            gouy_start = gouy(q)

        if t.left is not None:
            if is_x_plane:
                q = transform_q(t.left_abcd_x, q, t.nr, t.left.nr)
            else:
                q = transform_q(t.left_abcd_y, q, t.nr, t.left.nr)

        t = t.left

    if deg:
        return degrees(agouy)

    return agouy

cdef object compute_symbolic_acc_gouy(
    TraceTree t,
    object q_in,
    unicode direction,
    bint deg=True,
):
    cdef:
        # Total accumulated Gouy phase
        object agouy = 0.0
        # Gouy phase at start, end of a space
        object gouy_start = 0.0
        object gouy_end = 0.0
        # Beam parameter at current node
        object q = q_in

        bint is_x_plane = direction == "x"

    if t is None:
        return agouy

    if t.node.is_input:
        if t.left is None:
            return agouy

        if is_x_plane:
            q = transform_beam_param(t.sym_left_abcd_x.base, q, t.nr, t.left.nr)
        else:
            q = transform_beam_param(t.sym_left_abcd_y.base, q, t.nr, t.left.nr)

        t = t.left

    while t is not None:
        if t.node.is_input:
            gouy_end = q.gouy()

            agouy += gouy_end - gouy_start
        else:
            gouy_start = q.gouy()

        if t.left is not None:
            if is_x_plane:
                q = transform_beam_param(t.sym_left_abcd_x.base, q, t.nr, t.left.nr)
            else:
                q = transform_beam_param(t.sym_left_abcd_y.base, q, t.nr, t.left.nr)

        t = t.left

    if deg:
        return np.degrees(agouy)

    return agouy

### Arbitrary beam propagations ###

def propagate_beam(
    from_node=None,
    to_node=None,
    via_node=None,
    path=None,
    q_in=None,
    unicode direction="x",
    bint symbolic=False,
    solution_name=None,
    **kwargs,
):
    """Propagates a beam through a specified path, returning dictionaries
    of the beam parameter at each node and component.

    This method returns a :class:`.PropagationSolution` instance.

    See :ref:`propagating_beams` for details and examples on using this function.

    By setting the argument `symbolic` to true, this method will return symbolic
    representations of the beam parameters, ABCD matrices and accumulated Gouy phases.

    The argument `q_in` can be used to specify an arbitrary input beam parameter
    to be used at the starting node of the propagation. If not given then this
    will be determined from a call to :meth:`Model.beam_trace`. Arguments to this
    beam trace call can be passed via the `kwargs` of this method.

    Parameters
    ----------
    from_node : :class:`.Node`
        Node to trace from.

    to_node : :class:`.Node`
        Node to trace to.

    via_node : :class:`.Node`, optional
        Optional node to trace via.

    path : :class:`.OpticalPath`, optional
        A pre-generated path to use.

    q_in : :class:`.BeamParam`, complex, optional
        Beam parameter to use at starting node. If not specified then
        this will be determined from a beam trace. Note that, if specified,
        this can also be a symbolic beam parameter.

    direction : str, optional; default: "x"
        Plane of computation (can be 'x', 'y' or `None`).

    symbolic : bool, optional; default: False
        Flag determining whether to return a symbolic representation.
    """
    path = make_path(from_node, to_node, via_node, path)
    cdef TraceTree t = TraceTree.from_path(path.nodes_only)

    q_in = make_input_q(q_in, t.node, direction, **kwargs)
    if q_in.wavelength != t.node._model.lambda0:
        LOGGER.warning(
            "In propagate_beam:\n"
            "    Wavelength of input beam parameter (%s m) not equal "
            "to wavelength of model associated with path (%s m).",
            q_in.wavelength,
            t.node._model.lambda0,
        )
    if q_in.symbolic and not symbolic:
        LOGGER.info(
            "In propagate_beam:\n"
            "    Specified q_in argument is symbolic, switching on "
            "symbolic propagation."
        )
        symbolic = True

    if symbolic:
        node_info, comp_info = propagate_beam_symbolic(t, q_in, direction)
    else:
        node_info, comp_info = propagate_beam_numeric(t, q_in, direction)

    if solution_name is None:
        with cython.wraparound(True):
            fn = path.nodes_only[0]
            tn = path.nodes_only[-1]

        solution_name = f"Propagation_{fn.full_name}_{tn.full_name}_{direction}"
        if symbolic:
            solution_name += "_sym"

    return PropagationSolution(solution_name, node_info, comp_info, symbolic)

cdef tuple propagate_beam_numeric(
    TraceTree t,
    q_in,
    unicode direction,
):
    cdef:
        bint is_x_plane = direction == "x"
        object q = q_in
        # Beam parameters for computing Gouy phases over spaces
        complex_t q1, q2

        # Propagated distance
        double distance = 0.0

        dict node_info = {}
        dict comp_info = {}

        dict info_at_node, info_at_space, info_at_comp

    while t is not None:
        space = t.node.space
        info_at_space = comp_info.get(space, {})
        comp = t.node.component
        info_at_comp = comp_info.get(comp, {})

        if t.node.is_input:
            # Space was traversed so compute the accumulated Gouy over it
            if info_at_space:
                q1 = complex(info_at_space["q_in"])
                q2 = complex(q)

                info_at_space["acc_gouy"] = degrees(gouy(q2) - gouy(q1))

                distance += space.L.value

            info_at_space["q_out"] = q
        else:
            info_at_space["q_in"] = q

        info_at_comp[t.node] = q
        comp_info[space] = info_at_space
        comp_info[comp] = info_at_comp

        info_at_node = {
            "q": q,
            "z": distance,
            "ABCD": compute_numeric_abcd(t, direction)
        }
        node_info[t.node] = info_at_node

        if t.left is not None:
            if is_x_plane:
                q = transform_beam_param(t.left_abcd_x.base, q, t.nr, t.left.nr)
            else:
                q = transform_beam_param(t.left_abcd_y.base, q, t.nr, t.left.nr)

        t = t.left

    return node_info, comp_info

cdef tuple propagate_beam_symbolic(
    TraceTree t,
    q_in,
    unicode direction,
):
    cdef:
        bint is_x_plane = direction == "x"
        object q = q_in
        # Beam parameters for computing Gouy phases over spaces
        object q1, q2

        # Propagated distance
        object distance = 0.0

        dict node_info = {}
        dict comp_info = {}

        dict info_at_node, info_at_space, info_at_comp

    while t is not None:
        space = t.node.space
        info_at_space = comp_info.get(space, {})
        comp = t.node.component
        info_at_comp = comp_info.get(comp, {})

        if t.node.is_input:
            # Space was traversed so compute the accumulated Gouy over it
            if info_at_space:
                q1 = info_at_space["q_in"]
                q2 = q

                info_at_space["acc_gouy"] = np.degrees(q2.gouy() - q1.gouy())

                distance += space.L.ref

            info_at_space["q_out"] = q
        else:
            info_at_space["q_in"] = q

        info_at_comp[t.node] = q
        comp_info[space] = info_at_space
        comp_info[comp] = info_at_comp

        info_at_node = {
            "q": q,
            "z": distance,
            "ABCD": compute_symbolic_abcd(t, direction)
        }
        node_info[t.node] = info_at_node

        if t.left is not None:
            if is_x_plane:
                q = transform_beam_param(t.sym_left_abcd_x.base, q, t.nr, t.left.nr)
            else:
                q = transform_beam_param(t.sym_left_abcd_y.base, q, t.nr, t.left.nr)

        t = t.left

    return node_info, comp_info

### Astigmatism in a path

def astigmatism(
    from_node=None,
    to_node=None,
    via_node=None,
    path=None,
    qx_in=None,
    qy_in=None,
    bint symbolic=False,
    solution_name=None,
    **kwargs,
):
    """Computes the astigmatism in a given path of a model.

    Parameters
    ----------
    from_node : :class:`.Node`
        Node to trace from.

    to_node : :class:`.Node`
        Node to trace to.

    via_node : :class:`.Node`, optional
        Optional node to trace via.

    path : :class:`.OpticalPath`, optional
        A pre-generated path to use.

    qx_in : :class:`.BeamParam`, complex, optional
        Beam parameter, in the tangential plane, to use at starting node. If not
        specified then this will be determined from a beam trace. Note that,
        if specified, this can also be a symbolic beam parameter.

    qy_in : :class:`.BeamParam`, complex, optional
        Beam parameter, in the sagittal plane, to use at starting node. If not
        specified then this will be determined from a beam trace. Note that,
        if specified, this can also be a symbolic beam parameter.

    symbolic : bool, optional; default: False
        Flag determining whether to return a symbolic representation.
    """
    path = make_path(from_node, to_node, via_node, path)
    cdef TraceTree t = TraceTree.from_path(path.nodes_only)

    qx_in = make_input_q(qx_in, t.node, "x", **kwargs)
    if qx_in.wavelength != t.node._model.lambda0:
        LOGGER.warning(
            "In astigmatism:\n"
            "    Wavelength of input tangential beam parameter (%s m) not equal "
            "to wavelength of model associated with path (%s m).",
            qx_in.wavelength,
            t.node._model.lambda0,
        )

    qy_in = make_input_q(qy_in, t.node, "y", **kwargs)
    if qy_in.wavelength != t.node._model.lambda0:
        LOGGER.warning(
            "In astigmatism:\n"
            "    Wavelength of input sagittal beam parameter (%s m) not equal "
            "to wavelength of model associated with path (%s m).",
            qy_in.wavelength,
            t.node._model.lambda0,
        )

    if solution_name is None:
        with cython.wraparound(True):
            fn = path.nodes_only[0]
            tn = path.nodes_only[-1]

        solution_name = f"Astigmatism_{fn.full_name}_{tn.full_name}"
        if symbolic:
            solution_name += "_sym"

    if symbolic:
        node_info = astigmatism_symbolic(t, qx_in, qy_in)
    else:
        node_info = astigmatism_numeric(t, qx_in, qy_in)

    return AstigmatismSolution(solution_name, node_info, symbolic)

cdef dict astigmatism_numeric(TraceTree t, qx_in, qy_in):
    cdef:
        object qx = qx_in
        object qy = qy_in

        # Propagated distance
        double distance = 0.0

        object first_node = t.node
        dict node_info = {}

        dict info_at_node

    while t is not None:
        if t.node.is_input:
            if t.node != first_node:
                distance += t.node.space.L.value

        info_at_node = {
            "qx": qx,
            "qy": qy,
            "O": overlap(qx.q, qy.q),
            "z": distance,
        }
        node_info[t.node] = info_at_node

        if t.left is not None:
            qx = transform_beam_param(t.left_abcd_x.base, qx, t.nr, t.left.nr)
            qy = transform_beam_param(t.left_abcd_y.base, qy, t.nr, t.left.nr)

        t = t.left

    return node_info

cdef dict astigmatism_symbolic(TraceTree t, qx_in, qy_in):
    cdef:
        object qx = qx_in
        object qy = qy_in

        # Propagated distance
        object distance = 0.0

        object first_node = t.node
        dict node_info = {}

        dict info_at_node

    while t is not None:
        if t.node.is_input:
            if t.node != first_node:
                distance += t.node.space.L.ref

        info_at_node = {
            "qx": qx,
            "qy": qy,
            "O": BeamParam.overlap(qx, qy),
            "z": distance,
        }
        node_info[t.node] = info_at_node

        if t.left is not None:
            qx = transform_beam_param(t.sym_left_abcd_x.base, qx, t.nr, t.left.nr)
            qy = transform_beam_param(t.sym_left_abcd_y.base, qy, t.nr, t.left.nr)

        t = t.left

    return node_info

### Computing mode mismatches ###

def compute_cavity_mismatches(model, cav1=None, cav2=None):
    """Computes the mismatch parameter (see :meth:`.BeamParam.mismatch` for the equation)
    between cavities of the model.

    If either / both of `cav1`, `cav2` are not specified then these will be set to
    all the cavities of the model. This means that the default behaviour of this method
    (specifying no args) is to compute mismatches between each cavity in the model.

    Parameters
    ----------
    cav1 : :class:`.Cavity`, str, optional; default: None
        A single cavity object (or its name). Defaults to None such that
        all cavities are used.

    cav2 : :class:`.Cavity`, str, optional; default: None
        A single cavity object (or its name). Defaults to None such that
        all cavities are used.

    Returns
    -------
    mmx : float or dict
        If both `cav1` and `cav2` were specified then this will be a single number
        giving the mismatch between these cavities in the tangential plane.

        Otherwise, mmx is a dictionary of ``(c1, c2): mm_x`` mappings, where `c1`
        and `c2` are the cavity names and `mm_x` is the mismatch between any two
        cavities in the tangential plane.

    mmy : float or dict
        If both `cav1` and `cav2` were specified then this will be a single number
        giving the mismatch between these cavities in the sagittal plane.

        Otherwise, mmy is a dictionary of ``(c1, c2): mm_y`` mappings, where `c1`
        and `c2` are the cavity names and `mm_y` is the mismatch between any two
        cavities in the sagittal plane.
    """
    if cav1 is None:
        cavs_outer = model.cavities
    else:
        if isinstance(cav1, str):
            _c1 = model.elements.get(cav1)
        else:
            _c1 = cav1
        if not isinstance(_c1, Cavity):
            raise ValueError(f"Invalid argument type/name for cav1: {cav1}")

        cavs_outer = [_c1]

    if cav2 is None:
        cavs_inner = model.cavities
    else:
        if isinstance(cav2, str):
            _c2 = model.elements.get(cav2)
        else:
            _c2 = cav2
        if not isinstance(_c2, Cavity):
            raise ValueError(f"Invalid argument type/name for cav2: {cav2}")

        cavs_inner = [_c2]

    mismatches_x = {}
    mismatches_y = {}
    for c1 in cavs_outer:
        trace = model.beam_trace(store=False, enable_only=c1)
        for c2 in cavs_inner:
            if c1 is c2:
                mismatches_x[(c1.name, c2.name)] = mismatches_x[
                    (c2.name, c1.name)
                ] = 0
                mismatches_y[(c1.name, c2.name)] = mismatches_y[
                    (c2.name, c1.name)
                ] = 0
            else:
                q1x, q1y = trace[c2.source]
                q2x, q2y = c2.qx, c2.qy

                mmx = BeamParam.mismatch(q1x, q2x)
                mmy = BeamParam.mismatch(q1y, q2y)

                mismatches_x[(c1.name, c2.name)] = mismatches_x[
                    (c2.name, c1.name)
                ] = mmx
                mismatches_y[(c1.name, c2.name)] = mismatches_y[
                    (c2.name, c1.name)
                ] = mmy

    if cav1 is not None and cav2 is not None:
        return list(mismatches_x.values())[0], list(mismatches_y.values())[0]

    return mismatches_x, mismatches_y


### Convenience functions ###

cdef make_path(from_node, to_node, via_node, path):
    if path is not None:
        if from_node is not None or to_node is not None or via_node is not None:
            raise ValueError(
                "Cannot specify both path and any of "
                "(from_node, to_node, via_node)."
            )

        if not isinstance(path, OpticalPath):
            raise TypeError(
                "Expected path to be of type OpticalPath (i.e. return "
                "value of a Model.path call), but got an object of "
                f"type: {type(path)}"
            )
    else:
        if from_node is None or to_node is None:
            raise ValueError(
                "One of: path OR (from_node, to_node) must be specified."
            )

        model = from_node._model
        if to_node._model is not model:
            raise ValueError(
                f"{from_node.full_name} and {to_node.full_name} are from "
                "different models."
            )
        path = model.path(from_node, to_node, via_node=via_node)

    return path

def make_input_q(q_in, node, direction, **kwargs):
    model = node._model
    if q_in is None:
        trace = model.beam_trace(store=False, **kwargs)

        qx_in, qy_in = trace[node]
        if direction == "x":
            q_in = qx_in
        else:
            q_in = qy_in
    else:
        if not isinstance(q_in, BeamParam):
            q_in = BeamParam(
                q=q_in,
                wavelength=model.lambda0,
                nr=refractive_index(node),
            )

    return q_in
