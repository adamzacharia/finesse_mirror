from finesse.components.workspace cimport ConnectorWorkspace
from finesse.knm cimport KnmWorkspace
from finesse.simulations.base cimport NodeBeamParam
from finesse.simulations.basematrix cimport CarrierSignalMatrixSimulation
from finesse.cymath.complex cimport complex_t, DenseZMatrix
from cpython.ref cimport PyObject
from finesse.parameter cimport Parameter
import numpy as np
cimport numpy as np

cdef struct KnmInfo:
    bint has_been_set # False if component has not set the info for it
    int from_port_idx
    int to_port_idx
    bint is_transmission 
    # Refractive indices of adjacent spaces
    double nr_from 
    double nr_to
    # C-contiguous ABCD matrix views for this connection: assumes it is a 2x2!!
    double* abcd_x
    double* abcd_y
    # references to the Knm workspaces this information is associated with
    KnmWorkspace *K_ws_x
    KnmWorkspace *K_ws_y
    # misalignment information
    double *beta_x 
    double *beta_y 
    double *alpha
    double beta_y_factor
    double beta_x_factor
    bint alpha_is_changing
    bint beta_x_is_changing
    bint beta_y_is_changing
    # Pointer to a KnmMatrix
    DenseZMatrix *mtx

cdef class KnmConnectorWorkspace(ConnectorWorkspace):
    # Sequence of string reprs of the optical couplings
    # used by initialise_knm_matrices for convenience
    cdef readonly tuple str_couplings

    cdef initialise_knm_workspaces(KnmConnectorWorkspace ws)
    cdef void free_knm_workspaces(KnmConnectorWorkspace ws) nogil
    cdef void flag_changing_knm_workspaces(KnmConnectorWorkspace ws)
    cdef void update_changing_knm_workspaces(KnmConnectorWorkspace ws) nogil
    cdef void compute_scattering_matrices(KnmConnectorWorkspace ws)


cdef class KnmAutoConnectorWorkspace(KnmConnectorWorkspace): 
    cdef:
        readonly dict o2o # dict[str, (node, node)] for optical connections
        Py_ssize_t* onode_ids # An array of input, output ordered node ids for each port in index order
        KnmWorkspace* Kws # Array of workspaces for calculating Knm matricies
        int N_opt_ports
        int N_opt_conns
        KnmInfo *oconn_info
        
    cdef initialise_knm_workspaces(KnmAutoConnectorWorkspace ws)
    cdef void free_knm_workspaces(KnmAutoConnectorWorkspace ws) nogil
    cdef void flag_changing_knm_workspaces(KnmAutoConnectorWorkspace ws)
    cdef void update_changing_knm_workspaces(KnmAutoConnectorWorkspace ws) nogil
    cdef void compute_scattering_matrices(KnmAutoConnectorWorkspace ws)

    cpdef set_knm_info(self, connection, double[:,::1] abcd_x = ?, double[:,::1] abcd_y = ?,
            double nr_from=?, double nr_to=?,
            bint is_transmission=?,
            Parameter beta_x = ?,
            double beta_x_factor = ?,
            Parameter beta_y = ?,
            double beta_y_factor = ?,
            Parameter alpha = ?
        )