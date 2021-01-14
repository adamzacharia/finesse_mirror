from finesse.knm cimport KnmMatrix
from finesse.components.workspace cimport ConnectorWorkspace

import numpy as np

import finesse.components as components


cdef class KnmConnectorWorkspace(ConnectorWorkspace):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.initialise_knm_matrices()

    cdef int initialise_knm_matrices(self) except -1:
        # K<nm>_loss arrays should also be allocated for Surfaces
        # -> these give scattering losses from each (n,m) -> all (n',m')
        cdef bint make_knm_losses = isinstance(self.owner, components.Surface)

        for coupling in self.str_couplings:
            kmat = KnmMatrix(self.sim.model_data.homs_view, self.owner.name, coupling)
            setattr(self, f"K{coupling}", kmat)

            if make_knm_losses:
                setattr(self, f"K{coupling}_loss", np.ones(self.sim.nhoms))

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
