from finesse.components.workspace cimport ConnectorWorkspace

cdef class KnmConnectorWorkspace(ConnectorWorkspace):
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