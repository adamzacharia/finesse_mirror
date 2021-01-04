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
