#cython: profile=True, boundscheck=False, wraparound=False, initializedcheck=False

cimport cython

from finesse.cymath cimport complex_t
from finesse.cymath.gaussbeam cimport transform_q
from finesse.simulations.base cimport BaseSimulation, NodeBeamParam
from finesse.cmatrix cimport SubCCSView1DArray
from finesse.knm cimport (
    KnmMatrix,
    KnmWorkspace,
    knm_ws_init,
    knm_ws_free,
    knm_ws_is_changing,
    knm_ws_recompute_mismatch,
    compute_knm_matrix_bh,
    reverse_gouy_phases,
    zero_tem00_phase,
)
from finesse.symbols import Symbol

from cpython.ref cimport PyObject

ctypedef (double*, ) ptr_tuple_1

cdef class LensValues(BaseCValues):
    def __init__(LensValues self):
        # NOTE (sjr) May need separation into fx, fy if
        #            we add support for astigmatic lenses
        cdef ptr_tuple_1 ptr = (&self.f, )
        cdef tuple params = ("f", )
        self.setup(params, sizeof(ptr), <double**>&ptr)


cdef class LensConnections:
    def __cinit__(self, BaseSimulation sim):
        self.P1i_P2o = SubCCSView1DArray(sim.num_frequencies)
        self.P2i_P1o = SubCCSView1DArray(sim.num_frequencies)

        self.conn_ptrs.P1i_P2o = <PyObject**>self.P1i_P2o.views
        self.conn_ptrs.P2i_P1o = <PyObject**>self.P2i_P1o.views


cdef class LensWorkspace(ConnectorWorkspace):
    def __init__(self, owner, BaseSimulation sim, refill):
        super().__init__(
            owner,
            sim,
            refill,
            LensConnections(sim),
            LensValues()
        )
        self.lc = self.connections
        self.lv = self.values

        self.P1i_id = sim.node_id(owner.p1.i)
        self.P1o_id = sim.node_id(owner.p1.o)
        self.P2i_id = sim.node_id(owner.p2.i)
        self.P2o_id = sim.node_id(owner.p2.o)

    def __dealloc__(self):
        cdef cy_expr** all_elements[4]
        all_elements[:] = [
            self.sym_abcd_p1p2_x, self.sym_abcd_p1p2_y,
            self.sym_abcd_p2p1_x, self.sym_abcd_p2p1_y
        ]

        cdef Py_ssize_t k, i ,j
        for k in range(4):
            if all_elements[k] == NULL:
                continue

            for i in range(2):
                for j in range(2):
                    if all_elements[k][2 * i + j] != NULL:
                        cy_expr_free(all_elements[k][2 * i + j])

            free(all_elements[k])
            all_elements[k] = NULL

    cpdef compile_abcd_cy_exprs(self):
        cdef:
            object lens = self.owner
            list abcd_handles = list(lens._abcd_matrices.values())

        self.sym_abcd_p1p2_x = <cy_expr**> calloc(4, sizeof(cy_expr*))
        self.sym_abcd_p1p2_y = <cy_expr**> calloc(4, sizeof(cy_expr*))
        self.sym_abcd_p2p1_x = <cy_expr**> calloc(4, sizeof(cy_expr*))
        self.sym_abcd_p2p1_y = <cy_expr**> calloc(4, sizeof(cy_expr*))

        cdef cy_expr** all_elements[4]
        all_elements[:] = [
            self.sym_abcd_p1p2_x, self.sym_abcd_p1p2_y,
            self.sym_abcd_p2p1_x, self.sym_abcd_p2p1_y
        ]

        cdef Py_ssize_t k, i, j
        cdef object[:, ::1] M_sym
        for k in range(4):
            M_sym = abcd_handles[k][0]

            for i in range(2):
                for j in range(2):
                    if isinstance(M_sym[i][j], Symbol):
                        ch_sym = M_sym[i][j].eval(keep_changing_symbols=True)
                        if isinstance(ch_sym, Symbol):
                            all_elements[k][2 * i + j] = cy_expr_new()
                            cy_expr_init(all_elements[k][2 * i + j], ch_sym, self.sim)

    @cython.boundscheck(False)
    @cython.wraparound(False)
    @cython.initializedcheck(False)
    cpdef update_parameter_values(self):
        ConnectorWorkspace.update_parameter_values(self)

        cdef cy_expr** all_elements[4]
        all_elements[:] = [
            self.sym_abcd_p1p2_x, self.sym_abcd_p1p2_y,
            self.sym_abcd_p2p1_x, self.sym_abcd_p2p1_y
        ]
        cdef double* all_views[4]
        all_views[:] = [
            <double*>&self.abcd_p1p2_x[0][0], <double*>&self.abcd_p1p2_y[0][0],
            <double*>&self.abcd_p2p1_x[0][0], <double*>&self.abcd_p2p1_y[0][0]
        ]

        cdef Py_ssize_t k, i
        for k in range(4):
            for i in range(4):
                if all_elements[k][i] != NULL:
                    all_views[k][i] = cy_expr_eval(all_elements[k][i])


# TODO (sjr) make c_lens_fill function?

cdef void initialise_knm_workspaces(LensWorkspace ws) nogil:
    cdef:
        NodeBeamParam q_p1i = ws.sim.trace[ws.P1i_id]
        NodeBeamParam q_p1o = ws.sim.trace[ws.P1o_id]
        NodeBeamParam q_p2i = ws.sim.trace[ws.P2i_id]
        NodeBeamParam q_p2o = ws.sim.trace[ws.P2o_id]

        # Beam parameters for matched propagation of inputs
        complex_t qx_p1o_matched_trns, qy_p1o_matched_trns
        complex_t qx_p2o_matched_trns, qy_p2o_matched_trns

        double lambda0 = ws.sim.model_data.lambda0
        int maxtem = ws.sim.model_data.maxtem

    # Transmission at port p1 -> p2
    qx_p2o_matched_trns = transform_q(ws.abcd_p1p2_x, q_p1i.qx, ws.nr1, ws.nr2)
    knm_ws_init(
        &ws.K12_ws_x, qx_p2o_matched_trns, q_p2o.qx, 0, 0, ws.nr2, lambda0, maxtem,
    )
    qy_p2o_matched_trns = transform_q(ws.abcd_p1p2_y, q_p1i.qy, ws.nr1, ws.nr2)
    knm_ws_init(
        &ws.K12_ws_y, qy_p2o_matched_trns, q_p2o.qy, 0, 0, ws.nr2, lambda0, maxtem,
    )

    # Transmission at port p2 -> p1
    qx_p1o_matched_trns = transform_q(ws.abcd_p2p1_x, q_p2i.qx, ws.nr2, ws.nr1)
    knm_ws_init(
        &ws.K21_ws_x, qx_p1o_matched_trns, q_p1o.qx, 0, 0, ws.nr1, lambda0, maxtem,
    )
    qy_p1o_matched_trns = transform_q(ws.abcd_p2p1_y, q_p2i.qy, ws.nr2, ws.nr1)
    knm_ws_init(
        &ws.K21_ws_y, qy_p1o_matched_trns, q_p1o.qy, 0, 0, ws.nr1, lambda0, maxtem,
    )

cdef void free_knm_workspaces(LensWorkspace ws) nogil:
    knm_ws_free(&ws.K12_ws_x)
    knm_ws_free(&ws.K12_ws_y)
    knm_ws_free(&ws.K21_ws_x)
    knm_ws_free(&ws.K21_ws_y)

cdef void flag_changing_knm_workspaces(LensWorkspace ws):
    cdef:
        NodeBeamParam q_p1i = ws.sim.trace[ws.P1i_id]
        NodeBeamParam q_p2i = ws.sim.trace[ws.P2i_id]

        bint is_changing = q_p1i.is_changing or q_p2i.is_changing

    # Transmission at port p1 -> p2
    ws.K12_ws_x.is_mm_changing = is_changing
    ws.K12_ws_y.is_mm_changing = is_changing

    # Transmission at port p2 -> p1
    ws.K21_ws_x.is_mm_changing = is_changing
    ws.K21_ws_y.is_mm_changing = is_changing


cdef void update_changing_knm_workspaces(LensWorkspace ws) nogil:
    cdef:
        NodeBeamParam q_p1i = ws.sim.trace[ws.P1i_id]
        NodeBeamParam q_p1o = ws.sim.trace[ws.P1o_id]
        NodeBeamParam q_p2i = ws.sim.trace[ws.P2i_id]
        NodeBeamParam q_p2o = ws.sim.trace[ws.P2o_id]

        complex_t qx_p1o_matched_trns, qy_p1o_matched_trns
        complex_t qx_p2o_matched_trns, qy_p2o_matched_trns

    if ws.K12_ws_x.is_mm_changing:
        qx_p2o_matched_trns = transform_q(ws.abcd_p1p2_x, q_p1i.qx, ws.nr1, ws.nr2)
        knm_ws_recompute_mismatch(&ws.K12_ws_x, qx_p2o_matched_trns, q_p2o.qx)

    if ws.K12_ws_y.is_mm_changing:
        qy_p2o_matched_trns = transform_q(ws.abcd_p1p2_y, q_p1i.qy, ws.nr1, ws.nr2)
        knm_ws_recompute_mismatch(&ws.K12_ws_y, qy_p2o_matched_trns, q_p2o.qy)

    if ws.K21_ws_x.is_mm_changing:
        qx_p1o_matched_trns = transform_q(ws.abcd_p2p1_x, q_p2i.qx, ws.nr2, ws.nr1)
        knm_ws_recompute_mismatch(&ws.K21_ws_x, qx_p1o_matched_trns, q_p1o.qx)

    if ws.K21_ws_y.is_mm_changing:
        qy_p1o_matched_trns = transform_q(ws.abcd_p2p1_y, q_p2i.qy, ws.nr2, ws.nr1)
        knm_ws_recompute_mismatch(&ws.K21_ws_y, qy_p1o_matched_trns, q_p1o.qy)


cdef void compute_scattering_matrices(LensWorkspace ws):
    # Transmission p1 -> p2
    if knm_ws_is_changing(&ws.K12_ws_x) or knm_ws_is_changing(&ws.K12_ws_y):
        compute_knm_matrix_bh(&ws.K12_ws_x, &ws.K12_ws_y, ws.sim.homs_view, ws.K12.data_view)
        reverse_gouy_phases(ws.K12.data_view, ws.sim.homs_view, &ws.K12_ws_x, &ws.K12_ws_y, ws.K12.data_view)

        if ws.sim.model_data.zero_K00:
            zero_tem00_phase(ws.K12.data_view, ws.K12.data_view)

    # Transmission p2 -> p1
    if knm_ws_is_changing(&ws.K21_ws_x) or knm_ws_is_changing(&ws.K21_ws_y):
        compute_knm_matrix_bh(&ws.K21_ws_x, &ws.K21_ws_y, ws.sim.homs_view, ws.K21.data_view)
        reverse_gouy_phases(ws.K21.data_view, ws.sim.homs_view, &ws.K21_ws_x, &ws.K21_ws_y, ws.K21.data_view)

        if ws.sim.model_data.zero_K00:
            zero_tem00_phase(ws.K21.data_view, ws.K21.data_view)
