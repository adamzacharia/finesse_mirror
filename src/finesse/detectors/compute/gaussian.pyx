from libc.stdlib cimport calloc, free

cimport cython

cimport numpy as np
import numpy as np

from finesse.cymath cimport complex_t
from finesse.cymath.math cimport degrees
from finesse.cymath.gaussbeam cimport (
    gouy,
    waist_size,
    divergence,
    beam_size,
    z_q,
    z_R,
    radius_curvature,
    overlap,
    transform_q,
)
from finesse.detectors.workspace cimport (
    DetectorWorkspace,
    OutputFuncWrapper,
)
from finesse.components.workspace cimport ConnectorWorkspace
from finesse.components.modal.cavity cimport CavityWorkspace
from finesse.components.modal.space cimport SpaceWorkspace
from finesse.simulations.base cimport NodeBeamParam

from finesse.gaussian import BeamParam
from finesse.utilities import refractive_index


cdef enum Plane:
    X = 0
    Y = 1


### Beam Property Detector ###

cpdef enum BeamProperty:
    SIZE = 0
    WAISTSIZE = 1
    DISTANCE = 2
    RAYLEIGH = 3
    GOUY = 4
    DIVERGENCE = 5
    ROC = 6
    Q = 7

cdef class BPDetectorWorkspace(DetectorWorkspace):
    cdef readonly:
        Py_ssize_t node_index

        Plane plane
        BeamProperty detecting

    cdef public:
        double nr
        bint q_as_bp

    def __init__(self, owner, sim):
        super().__init__(owner, sim)

        self.node_index = self.sim.carrier.node_id(owner.node)
        self.plane = X if owner.direction == "x" else Y
        self.detecting = owner.detecting

        self.set_output_fn(bp_detector_output)


bp_detector_output = OutputFuncWrapper.make_from_ptr(c_bp_detector_output)
cdef c_bp_detector_output(DetectorWorkspace dws):
    cdef:
        BPDetectorWorkspace ws = <BPDetectorWorkspace> dws
        NodeBeamParam trace_entry = ws.sim.trace[ws.node_index]
        complex_t q

        double lambda0 = ws.sim.model_data.lambda0

    if ws.plane == X:
        q = trace_entry.qx
    else:
        q = trace_entry.qy

    if ws.detecting == BeamProperty.SIZE:
        return beam_size(q, ws.nr, lambda0)
    if ws.detecting == BeamProperty.WAISTSIZE:
        return waist_size(q, ws.nr, lambda0)
    if ws.detecting == BeamProperty.DIVERGENCE:
        return divergence(q, ws.nr, lambda0)
    if ws.detecting == BeamProperty.DISTANCE:
        return z_q(q)
    if ws.detecting == BeamProperty.RAYLEIGH:
        return z_R(q)
    if ws.detecting == BeamProperty.GOUY:
        return gouy(q)
    if ws.detecting == BeamProperty.ROC:
        return radius_curvature(q)
    if ws.detecting == BeamProperty.Q:
        if not ws.q_as_bp:
            return q

        return BeamParam(lambda0, ws.nr, q)


### Cavity Detector ###

cpdef enum CavityProperty:
    LENGTH = 0
    RTGOUY = 1
    LOSS = 2
    FINESSE = 3
    FSR = 4
    FWHM = 5
    POLE = 6
    MODESEP = 7
    EIGENMODE = 8
    STABILITY = 9
    RESOLUTION = 10
    W = 11
    W0 = 12
    Z = 13
    SOURCEROC = 14
    TAU = 15

cdef class CPDetectorWorkspace(DetectorWorkspace):
    cdef readonly:
        Py_ssize_t node_index

        Plane plane
        CavityProperty detecting

        CavityWorkspace cav_ws

    cdef public:
        double nr
        bint q_as_bp

    def __init__(self, owner, sim):
        super().__init__(owner, sim)

        self.cav_ws = self.sim.cavity_workspaces[owner.cavity]
        self.node_index = self.sim.carrier.node_id(owner.cavity.source)
        self.plane = X if owner.direction == "x" else Y
        self.detecting = owner.detecting

        # If a property which doesn't depend on valid beam parameters is being
        # detected then set self.ignore_sim_mask to True so that it still
        # gets computed when an invalid trace point is encountered
        no_q_dependency = (
            CavityProperty.LENGTH,
            CavityProperty.LOSS,
            CavityProperty.FINESSE,
            CavityProperty.FSR,
            CavityProperty.FWHM,
            CavityProperty.POLE,
            CavityProperty.TAU,
            CavityProperty.RTGOUY,
            CavityProperty.MODESEP,
            CavityProperty.STABILITY,
            CavityProperty.RESOLUTION,
        )
        self.ignore_sim_mask = self.detecting in no_q_dependency

        self.set_output_fn(cp_detector_output)


cp_detector_output = OutputFuncWrapper.make_from_ptr(c_cp_detector_output)
cdef c_cp_detector_output(DetectorWorkspace dws):
    cdef:
        CPDetectorWorkspace ws = <CPDetectorWorkspace> dws
        complex_t q

        double lambda0 = ws.sim.model_data.lambda0

    if ws.detecting == CavityProperty.LENGTH:
        return ws.cav_ws.length
    if ws.detecting == CavityProperty.LOSS:
        return ws.cav_ws.loss
    if ws.detecting == CavityProperty.FINESSE:
        return ws.cav_ws.finesse
    if ws.detecting == CavityProperty.FSR:
        return ws.cav_ws.fsr
    if ws.detecting == CavityProperty.FWHM:
        return ws.cav_ws.fwhm
    if ws.detecting == CavityProperty.POLE:
        return ws.cav_ws.pole
    if ws.detecting == CavityProperty.TAU:
        return ws.cav_ws.tau
    if ws.detecting == CavityProperty.RTGOUY:
        if ws.plane == X:
            return degrees(ws.cav_ws.rt_gouy_x)
        return degrees(ws.cav_ws.rt_gouy_y)
    if ws.detecting == CavityProperty.MODESEP:
        if ws.plane == X:
            return ws.cav_ws.Df_x
        return ws.cav_ws.Df_y
    if ws.detecting == CavityProperty.STABILITY:
        if ws.plane == X:
            return ws.cav_ws.gx
        return ws.cav_ws.gy
    if ws.detecting == CavityProperty.RESOLUTION:
        if ws.plane == X:
            return ws.cav_ws.Sx
        return ws.cav_ws.Sy

    # FIXME (sjr) Should add is_stable_x and is_stable_y fields to CavityWorkspace
    #             as one plane could be unstable but the other not so following
    #             properties would indeed be computable for former plane
    if not ws.cav_ws.is_stable:
        return np.nan

    if ws.plane == X:
        q = ws.cav_ws.qx
    else:
        q = ws.cav_ws.qy

    if ws.detecting == CavityProperty.EIGENMODE:
        if not ws.q_as_bp:
            return q

        return BeamParam(lambda0, ws.nr, q)
    if ws.detecting == CavityProperty.W:
        return beam_size(q, ws.nr, lambda0)
    if ws.detecting == CavityProperty.W0:
        return waist_size(q, ws.nr, lambda0)
    if ws.detecting == CavityProperty.Z:
        return z_q(q)
    if ws.detecting == CavityProperty.SOURCEROC:
        return radius_curvature(q)


### Astigmatism Detector ###

cdef class AstigmatismDetectorWorkspace(DetectorWorkspace):
    cdef readonly:
        Py_ssize_t node_index

    def __init__(self, owner, sim):
        super().__init__(owner, sim)
        self.node_index = self.sim.carrier.node_id(owner.node)

        self.set_output_fn(astig_detector_output)

astig_detector_output = OutputFuncWrapper.make_from_ptr(c_astig_detector_output)
cdef c_astig_detector_output(DetectorWorkspace dws):
    cdef:
        AstigmatismDetectorWorkspace ws = <AstigmatismDetectorWorkspace> dws
        NodeBeamParam trace_entry = ws.sim.trace[ws.node_index]
        complex_t qx, qy

    qx = trace_entry.qx
    qy = trace_entry.qy

    return 1.0 - overlap(qx, qy)


### Mode Mismatch Detector ###

cdef class ModeMismatchDetectorWorkspace(DetectorWorkspace):
    cdef readonly:
        Py_ssize_t node1_index
        Py_ssize_t node2_index
        double nr1
        double nr2

        int pscale
        Plane plane
    cdef:
        const double[:, ::1] abcd

    def __init__(self, owner, sim):
        super().__init__(owner, sim)

        node1, node2 = owner.in_node, owner.out_node
        comp = node1.component
        direction = owner.direction

        cdef ConnectorWorkspace ws = None
        for cws in self.sim.workspaces:
            if cws.owner is comp:
                ws = cws
                break

        if ws is None:
            raise RuntimeError(
                "Bug encountered! Could not find a workspace associated "
                f"with the component of name {comp.name}"
            )

        self.node1_index = self.sim.carrier.node_id(node1)
        self.node2_index = self.sim.carrier.node_id(node2)
        self.nr1 = refractive_index(node1)
        self.nr2 = refractive_index(node2)

        self.pscale = 100 if owner.in_percent else 1
        self.plane = X if owner.direction == "x" else Y

        p1name, p2name = node1.port.name, node2.port.name
        # First case is if connector ws has single abcd
        # matrix view for all couplings
        if hasattr(ws, "abcd"):
            self.abcd = ws.abcd
        # Next is a connector ws with abcd views same for
        # each node coupling but different for x,y planes
        # e.g. a lens
        elif hasattr(ws, f"abcd_{direction}"):
            self.abcd = getattr(ws, f"abcd_{direction}")
        # If not then check for connector ws with abcd views
        # which are different for each node coupling and x,y
        # plane --- e.g. a mirror or beam splitter
        elif hasattr(ws, f"abcd_{p1name}{p2name}_{direction}"):
            self.abcd = getattr(ws, f"abcd_{p1name}{p2name}_{direction}")
        # Finally, if the connector does not define any abcd
        # matrix views then simply use identity matrix
        else:
            self.abcd = np.eye(2)

        self.set_output_fn(mode_mismatch_detector_output)


mode_mismatch_detector_output = OutputFuncWrapper.make_from_ptr(c_mode_mismatch_detector_output)
@cython.boundscheck(False)
@cython.wraparound(False)
@cython.initializedcheck(False)
cdef c_mode_mismatch_detector_output(DetectorWorkspace dws):
    cdef:
        ModeMismatchDetectorWorkspace ws = <ModeMismatchDetectorWorkspace> dws
        NodeBeamParam bp1 = ws.sim.trace[ws.node1_index]
        NodeBeamParam bp2 = ws.sim.trace[ws.node2_index]
        complex_t q1, q2
        complex_t q1p

    if ws.plane == Plane.X:
        q1 = bp1.qx
        q2 = bp2.qx
    else:
        q1 = bp1.qy
        q2 = bp2.qy

    q1p = transform_q(ws.abcd, q1, ws.nr1, ws.nr2)

    return ws.pscale * (1.0 - overlap(q1p, q2))


### Accumulated Gouy Phase Detector ###

cdef class GouyDetectorWorkspace(DetectorWorkspace):
    cdef double** gouy_targets
    cdef Py_ssize_t N

    def __init__(self, owner, sim):
        super().__init__(owner, sim)

        cdef list spaces = owner.spaces
        self.N = len(spaces)

        self.gouy_targets = <double**> calloc(self.N, sizeof(double*))
        if self.gouy_targets == NULL:
            raise MemoryError()

        cdef Plane plane = X if owner.direction == "x" else Y

        cdef SpaceWorkspace sws
        cdef Py_ssize_t i, j
        for i in range(self.N):
            space = spaces[i]
            for ws in sim.workspaces:
                if ws.owner is space:
                    sws = <SpaceWorkspace> ws
                    if plane == X:
                        self.gouy_targets[i] = &(sws.sv.gouy_x)
                    else:
                        self.gouy_targets[i] = &(sws.sv.gouy_y)

                    break

            if self.gouy_targets[i] == NULL:
                raise RuntimeError(
                    "Bug encountered! Could not find a workspace associated "
                    f"with the Space of name {space.name}"
                )

        self.set_output_fn(acc_gouy_detector_output)

    def __dealloc__(self):
        if self.gouy_targets != NULL:
            free(self.gouy_targets)
            self.gouy_targets = NULL


acc_gouy_detector_output = OutputFuncWrapper.make_from_ptr(c_acc_gouy_detector_output)
cdef c_acc_gouy_detector_output(DetectorWorkspace dws):
    cdef:
        GouyDetectorWorkspace ws = <GouyDetectorWorkspace> dws

        Py_ssize_t i
        double acc = 0.0

    for i in range(ws.N):
        acc += ws.gouy_targets[i][0]

    return acc
