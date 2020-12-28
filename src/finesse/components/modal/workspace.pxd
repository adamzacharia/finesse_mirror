from finesse.components.workspace cimport ConnectorWorkspace

cdef class KnmConnectorWorkspace(ConnectorWorkspace):
    # Sequence of string reprs of the optical couplings
    # used by initialise_knm_matrices for convenience
    cdef readonly tuple str_couplings

    cdef int initialise_knm_matrices(self) except -1
    cdef void initialise_knm_workspaces(KnmConnectorWorkspace ws) nogil
    cdef void free_knm_workspaces(KnmConnectorWorkspace ws) nogil
    cdef void flag_changing_knm_workspaces(KnmConnectorWorkspace ws)
    cdef void update_changing_knm_workspaces(KnmConnectorWorkspace ws) nogil
    cdef void compute_scattering_matrices(KnmConnectorWorkspace ws)
