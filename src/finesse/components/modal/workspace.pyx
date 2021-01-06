import numpy as np
cimport numpy as np
import logging

from libc.stdlib cimport free, malloc, calloc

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
from finesse.cymath.gaussbeam cimport c_transform_q
from finesse.components.workspace cimport ConnectorWorkspace
from finesse.components.general import NodeType
from finesse.simulations.base cimport BaseSimulation, NodeBeamParam
import finesse.components as components


LOGGER = logging.getLogger(__name__)


cdef class KnmConnectorWorkspace(ConnectorWorkspace):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.initialise_knm_matrices()

    cdef int initialise_knm_matrices(self) except -1:
        # K<nm>_loss arrays should also be allocated for Surfaces
        # -> these give scattering losses from each (n,m) -> all (n',m')
        cdef bint make_knm_losses = isinstance(self.owner, components.Surface)

        # Only allocate new memory for scattering matrices for the carrier simulation...
        if not self.sim.is_audio:
            for coupling in self.str_couplings:
                kmat = KnmMatrix(self.sim.homs_view, self.owner.name, coupling)
                setattr(self, f"K{coupling}", kmat)

                if make_knm_losses:
                    setattr(self, f"K{coupling}_loss", np.ones(self.sim.nhoms))

        # ... audio simulation will use the carrier Knm matrices.
        else:
            DC = self.sim.DC
            DC_workspaces = list(filter(lambda x: x.owner is self.owner, DC.workspaces))
            if not DC_workspaces:
                raise RuntimeError(
                    "Bug encountered! Could not find a DC simulation workspace "
                    f"associated with component of name {self.owner.name}"
                )
            if len(DC_workspaces) > 1:
                raise RuntimeError(
                    "Bug encountered! Found multiple workspaces in the DC simulation "
                    f"associated with component of name {self.owner.name}"
                )

            DC_ws = DC_workspaces[0]

            for coupling in self.str_couplings:
                setattr(self, f"K{coupling}", getattr(DC_ws, f"K{coupling}"))
                if make_knm_losses:
                    setattr(self, f"K{coupling}_loss", getattr(DC_ws, f"K{coupling}_loss"))

        return 0

    cdef void initialise_knm_workspaces(KnmConnectorWorkspace self) nogil:
        pass

    cdef void free_knm_workspaces(KnmConnectorWorkspace self) nogil:
        pass

    cdef void flag_changing_knm_workspaces(KnmConnectorWorkspace self):
        pass

    cdef void update_changing_knm_workspaces(KnmConnectorWorkspace self) nogil:
        pass

    cdef void compute_scattering_matrices(KnmConnectorWorkspace self):
        pass


cdef class KnmAutoConnectorWorkspace(KnmConnectorWorkspace):
    def __init__(self, object owner, BaseSimulation sim, *args, **kwargs):
        # Here we automatically generate the coupling strings used
        # for generating the Knm matricies. We use the optical to optical
        # connections that have been registered, the port number is taken
        # from the order in which they are added to the component. I guess
        # there could also be a more explicit defition of the port "index"
        # given in the _add_port method but we'll use this for now.

        # TODO ddb could store index in port object perhaps, along with the
        # list of optical ports
        self.o2o = owner.all_optical_connections
        oports = list(p for p in owner.ports if p.type == NodeType.OPTICAL)

        self.N_opt_ports = len(oports)
        self.N_opt_conns = len(self.o2o)

        self.onode_ids = <int*> malloc(sizeof(int) * self.N_opt_ports * 2)
        if not self.onode_ids:
            raise MemoryError()

        self.oconn_info = <KnmInfo*> calloc(sizeof(KnmInfo), self.N_opt_conns)
        if not self.oconn_info:
            raise MemoryError()

        # 2 lots per connection because of x and y planes
        self.Kws = <KnmWorkspace*> calloc(sizeof(KnmWorkspace), 2*self.N_opt_conns) 
        if not self.Kws:
            raise MemoryError()

        # need these node ids for the simulation for indexing traces
        for i, p in enumerate(oports):
            self.onode_ids[2*i] = sim.node_id(p.i)
            self.onode_ids[2*i+1] = sim.node_id(p.o)
        
        str_couplings = []
        for i, (conn, (f, t)) in enumerate(self.o2o.items()):
            a = oports.index(f.port)
            b = oports.index(t.port)
            str_couplings.append(f"{a+1}{b+1}")
            self.oconn_info[i].from_port_idx = a
            self.oconn_info[i].to_port_idx = b
            self.oconn_info[i].K_ws_x = &self.Kws[2*i]
            self.oconn_info[i].K_ws_y = &self.Kws[2*i+1]

        self.str_couplings = tuple(str_couplings)
        super().__init__(owner, sim, *args, **kwargs)
    
    def __dealloc__(self):
        if self.onode_ids:
            free(self.onode_ids)
        if self.oconn_info:
            free(self.oconn_info)
        if self.Kws:
            free(self.Kws)

    cpdef set_knm_info(self, connection, double[:,::1] abcd_x, double[:,::1] abcd_y, double nr1, double nr2, bint is_transmission):
        """Python facing method to set how Knm calculations should be handled for a 
        particular connection. When the workspace is being created this should be called if modal
        simualtions are being used. This then sets which ABCD matricies to use, various parameters
        required, and whether the connection is a transmission or reflection.
        """   
        cdef:
            KnmInfo *conn
            int index

        if abcd_x.shape[0] != abcd_x.shape[1] != 2:
            raise Exception("ABCD X is not 2x2")
        if abcd_y.shape[0] != abcd_y.shape[1] != 2:
            raise Exception("ABCD Y is not 2x2")
        # First find the connection str in our connections then store the information)
        if connection not in self.o2o:
            raise Exception(f"Connection {connection} is not a valid connection in the element {self.owner}")
        
        index = list(self.o2o.keys()).index(connection)
        conn = &self.oconn_info[index]
        conn.abcd_x = &abcd_x[0, 0]
        conn.abcd_y = &abcd_y[0, 0]
        conn.is_transmission = is_transmission
        conn.nr_from = nr1
        conn.nr_to = nr2
        conn.beta_x = NULL
        conn.beta_y = NULL
        conn.beta_x_factor = 0
        conn.beta_y_factor = 0

    cdef void initialise_knm_workspaces(KnmAutoConnectorWorkspace self) nogil:
        cdef:
            NodeBeamParam *q_from
            NodeBeamParam *q_to
            KnmInfo *info
            # Beam parameters for matched propagation of inputs
            complex_t qx_o_matched_trns, qy_o_matched_trns

            double lambda0 = self.sim.model_data.lambda0
            int maxtem = self.sim.model_data.maxtem
            int i = 0
            double beta_x, beta_y

        # Loop over the node ids stored in input, output pairs and get the 
        # beam param data
        for i in range(self.N_opt_conns):
            info = &self.oconn_info[i]
            q_from = &self.sim.trace[info.from_port_idx]
            q_to = &self.sim.trace[info.to_port_idx]
            # Beam parameters after propagation through the connections ABCD
            qx_o_matched_trns = c_transform_q(info.abcd_x, q_from.qx, info.nr_from, info.nr_to)
            qy_o_matched_trns = c_transform_q(info.abcd_y, q_from.qy, info.nr_from, info.nr_to)
            # Get any misalignment factor is one has been set
            beta_x = info.beta_x[0] if info.beta_x else 0
            beta_y = info.beta_y[0] if info.beta_y else 0
            # Initialise the Knm workspaces with the current values
            knm_ws_init(
                info.K_ws_x, qx_o_matched_trns, q_to.qx, beta_x, info.beta_x_factor, info.nr_to, lambda0, maxtem
            )
            knm_ws_init(
                info.K_ws_y, qy_o_matched_trns, q_to.qy, beta_y, info.beta_y_factor, info.nr_to, lambda0, maxtem,
            )

    cdef void free_knm_workspaces(KnmAutoConnectorWorkspace self) nogil:
        cdef:
            int i
            KnmWorkspace *kws = NULL
            
        for i in range(2*self.N_opt_conns):
            if not self.Kws[i]:
                knm_ws_free(&self.Kws[i])

    cdef void flag_changing_knm_workspaces(KnmAutoConnectorWorkspace self):
        cdef:
            NodeBeamParam *q_from
            NodeBeamParam *q_to
            KnmInfo *info
            bint is_changing

        for i in range(self.N_opt_conns):
            info = &self.oconn_info[i]
            q_from = &self.sim.trace[info.from_port_idx]
            q_to = &self.sim.trace[info.to_port_idx]
            is_changing = q_from.is_changing or q_to.is_changing
            info.K_ws_x.is_mm_changing = is_changing
            info.K_ws_y.is_mm_changing = is_changing

            if knm_ws_is_changing(info.K_ws_x) or knm_ws_is_changing(info.K_ws_y):
                LOGGER.debug(f"{self.owner.name}.K{info.from_port_idx+1}{info.to_port_idx+2} is changing", )

    cdef void update_changing_knm_workspaces(KnmAutoConnectorWorkspace self) nogil:
        cdef:
            NodeBeamParam *q_from
            NodeBeamParam *q_to
            KnmInfo *info
            complex_t qx_o_matched_trns, qy_o_matched_trns

        for i in range(self.N_opt_conns):
            info = &self.oconn_info[i]
            q_from = &self.sim.trace[info.from_port_idx]
            q_to = &self.sim.trace[info.to_port_idx]

            if info.K_ws_x.is_mm_changing:
                qx_o_matched_trns = c_transform_q(info.abcd_x, q_from.qx, info.nr_from, info.nr_to)
                knm_ws_recompute_mismatch(info.K_ws_x, qx_o_matched_trns, q_to.qx)

            if info.K_ws_y.is_mm_changing:
                qy_o_matched_trns = c_transform_q(info.abcd_y, q_from.qy, info.nr_from, info.nr_to)
                knm_ws_recompute_mismatch(info.K_ws_y, qy_o_matched_trns, q_to.qy)
    
    cdef void compute_scattering_matrices(KnmAutoConnectorWorkspace self):
        cdef:
            NodeBeamParam *q_from
            NodeBeamParam *q_to
            KnmInfo *info
            complex_t qx_o_matched_trns, qy_o_matched_trns

        for i in range(self.N_opt_conns):
            info = &self.oconn_info[i]
            # Transmission
            if knm_ws_is_changing(info.K_ws_x) or knm_ws_is_changing(info.K_ws_y):
                #compute_knm_matrix_bh(info.K_ws_x, info.K_ws_y, self.sim.homs_view, self.K12.data_view)
                reverse_gouy_phases(self.K12.data_view, self.sim.homs_view, info.K_ws_x, info.K_ws_y, self.K12.data_view)

                #if self.sim.model_data.zero_K00:
                #    zero_tem00_phase(self.K12.data_view, self.K12.data_view)