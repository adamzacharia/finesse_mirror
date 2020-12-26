from finesse.components.workspace cimport ConnectorWorkspace

cdef class KnmConnectorWorkspace(ConnectorWorkspace):
    cdef void initialise_knm_workspaces(KnmConnectorWorkspace ws) nogil
    cdef void free_knm_workspaces(KnmConnectorWorkspace ws) nogil
    cdef void flag_changing_knm_workspaces(KnmConnectorWorkspace ws)
    cdef void update_changing_knm_workspaces(KnmConnectorWorkspace ws) nogil
    cdef void compute_scattering_matrices(KnmConnectorWorkspace ws)