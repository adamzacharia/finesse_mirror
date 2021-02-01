from finesse.components.workspace cimport ConnectorWorkspace, FillFuncWrapper
from finesse.element cimport BaseCValues
from finesse.cmatrix cimport SubCCSView, SubCCSView1DArray
from finesse.knm cimport KnmMatrix, KnmWorkspace
from finesse.simulations.base cimport ModelData
from finesse.frequency cimport frequency_info_t
from finesse.components.modal.workspace cimport KnmAutoConnectorWorkspace

import numpy as np
cimport numpy as np


cdef class ModulatorWorkspace(KnmAutoConnectorWorkspace):
    cdef public:
        # Complete scattering matrices for each propagation direction
        KnmMatrix K12
        KnmMatrix K21

        # Refractive indices of adjacent spaces
        double nr1
        double nr2

        dict sig_coupling_orders
        dict car_coupling_orders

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

    cdef initialise_knm_workspaces(self)
