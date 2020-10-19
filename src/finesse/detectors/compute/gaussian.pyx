from finesse.cymath cimport complex_t
from finesse.cymath.gaussbeam cimport (
    gouy,
    waist_size,
    divergence,
    beam_size,
    z_q,
    z_R,
    radius_curvature,
    overlap,
)
from finesse.components.matrixfill cimport (
    DetectorWorkspace,
    OutputFuncWrapper,
)
from finesse.components.modal.cavity cimport CavityWorkspace
from finesse.simulations.base cimport BaseSimulation, NodeBeamParam


cdef enum Plane:
    X = 0
    Y = 1

### bp detector ###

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
        BaseSimulation sim
        Py_ssize_t node_index

        Plane plane
        BeamProperty detecting

    cdef public:
        double nr

    def __init__(self, owner, sims):
        super().__init__(owner, sims)

        for sim in sims:
            if sim.is_audio:
                continue

            self.sim = sim

        self.node_index = self.sim.node_id(owner.node)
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
        return q


### cp detector ###

cpdef enum CavityProperty:
    LENGTH = 0
    SOURCEGOUY = 1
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
        BaseSimulation sim
        Py_ssize_t node_index

        Plane plane
        CavityProperty detecting

        CavityWorkspace cav_ws

    cdef public:
        double nr

    def __init__(self, owner, sims):
        super().__init__(owner, sims)

        for sim in sims:
            if sim.is_audio:
                continue

            self.sim = sim

        self.cav_ws = self.sim.cavity_workspaces[owner.cavity]
        self.node_index = self.sim.node_id(owner.cavity.source)
        self.plane = X if owner.direction == "x" else Y
        self.detecting = owner.detecting

        self.set_output_fn(cp_detector_output)


cp_detector_output = OutputFuncWrapper.make_from_ptr(c_cp_detector_output)
cdef c_cp_detector_output(DetectorWorkspace dws):
    cdef:
        CPDetectorWorkspace ws = <CPDetectorWorkspace> dws
        NodeBeamParam trace_entry = ws.sim.trace[ws.node_index]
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
    if ws.detecting == CavityProperty.SOURCEGOUY:
        if ws.plane == X:
            return ws.cav_ws.rt_gouy_x
        return ws.cav_ws.rt_gouy_y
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

    if ws.plane == X:
        q = trace_entry.qx
    else:
        q = trace_entry.qy

    if ws.detecting == CavityProperty.EIGENMODE:
        return q
    if ws.detecting == CavityProperty.W:
        return beam_size(q, ws.nr, lambda0)
    if ws.detecting == CavityProperty.W0:
        return waist_size(q, ws.nr, lambda0)
    if ws.detecting == CavityProperty.Z:
        return z_q(q)
    if ws.detecting == CavityProperty.SOURCEROC:
        return radius_curvature(q)


### astigmatism detector ###

cdef class AstigmatismDetectorWorkspace(DetectorWorkspace):
    cdef readonly:
        BaseSimulation sim
        Py_ssize_t node_index

    def __init__(self, owner, sims):
        super().__init__(owner, sims)

        for sim in sims:
            if sim.is_audio:
                continue

            self.sim = sim

        self.node_index = self.sim.node_id(owner.node)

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
