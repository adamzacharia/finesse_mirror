from finesse.cmatrix cimport SubCCSView
from finesse.components.workspace cimport ConnectorWorkspace, FillFuncWrapper
from finesse.frequency cimport frequency_info_t
from finesse.simulations.basematrix cimport MatrixSystemSolver

cdef class NothingNoiseSources:
    def __cinit__(self, MatrixSystemSolver mtx):
        cdef:
            int Nfo =  mtx.optical_frequencies.size

        self.P1i = SubCCSView2DArray(Nfo, Nfo)
        self.P2i = SubCCSView2DArray(Nfo, Nfo)
        self.ptrs.P1i = <PyObject***>self.P1i.views
        self.ptrs.P2i = <PyObject***>self.P2i.views


cdef class NothingWorkspace(ConnectorWorkspace):
    def __init__(self, owner, sim):
        super().__init__(
            owner,
            sim,
            False,
            False,
            noise_sources=NothingNoiseSources(sim.signal) if sim.signal else None
        )
        self.ns = self.signal.noise_sources if sim.signal else None
        self.p1_connected = owner.p1.is_connected
        self.p2_connected = owner.p2.is_connected


nothing_fill_qnoise = FillFuncWrapper.make_from_ptr(c_nothing_fill_qnoise)
cdef c_nothing_fill_qnoise(ConnectorWorkspace cws):
    r"""
    Fills the quantum noise input matrix elements corresponding to this `nothing`.
    """
    cdef:
        NothingWorkspace ws = cws
        double qn
        frequency_info_t *freq
        nothing_noise_sources noises = ws.ns.ptrs

        Py_ssize_t i

    for i in range(ws.sim.signal.optical_frequencies.size):
        freq = &(ws.sim.signal.optical_frequencies.frequency_info[i])

        qn = ws.sim.model_data.UNIT_VACUUM / 2 * (1 + freq.f_car[0] / ws.sim.model_data.f0)
        if not ws.p1_connected:
            if noises.P1i[freq.index][freq.index]:
                (<SubCCSView>noises.P1i[freq.index][freq.index]).fill_za(qn)
        if not ws.p2_connected:
            if noises.P2i[freq.index][freq.index]:
                (<SubCCSView>noises.P2i[freq.index][freq.index]).fill_za(qn)
