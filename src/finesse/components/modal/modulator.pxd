from finesse.components.workspace cimport ConnectorWorkspace, FillFuncWrapper
from finesse.element cimport BaseCValues
from finesse.cmatrix cimport SubCCSView, SubCCSView1DArray
from finesse.knm cimport KnmMatrix, KnmWorkspace
from finesse.simulations.base cimport frequency_info_t, ModelData, BaseSimulation
from finesse.components.modal.workspace cimport KnmConnectorWorkspace

import numpy as np
cimport numpy as np


cdef class ModulatorWorkspace(KnmConnectorWorkspace):
    cdef public:
        # Complete scattering matrices for each propagation direction
        KnmMatrix K12
        KnmMatrix K21

        # Refractive indices of adjacent spaces
        double nr1
        double nr2

        dict coupling_orders

    cdef:
        # Indices (in sim._c_node_info and sim.trace) of nodes
        Py_ssize_t P1i_id
        Py_ssize_t P1o_id
        Py_ssize_t P2i_id
        Py_ssize_t P2o_id

        KnmWorkspace K12_ws_x
        KnmWorkspace K12_ws_y
        KnmWorkspace K21_ws_x
        KnmWorkspace K21_ws_y


    cdef void initialise_knm_workspaces(ModulatorWorkspace ws) nogil
    cdef void free_knm_workspaces(ModulatorWorkspace ws) nogil
    cdef void flag_changing_knm_workspaces(ModulatorWorkspace ws)
    cdef void update_changing_knm_workspaces(ModulatorWorkspace ws) nogil
    cdef void compute_scattering_matrices(ModulatorWorkspace ws)
