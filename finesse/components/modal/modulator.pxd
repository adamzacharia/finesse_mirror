from finesse.components.matrixfill cimport ConnectorWorkspace, BaseCValues
from finesse.cmatrix cimport SubCCSView, SubCCSView1DArray
from finesse.knm cimport KnmMatrix
from finesse.simulations.base cimport frequency_info_t, ModelData, BaseSimulation

import numpy as np
cimport numpy as np


cdef class ModulatorWorkspace(ConnectorWorkspace):
    cdef public:
        np.ndarray Is
        KnmMatrix K12
        KnmMatrix K21
        np.ndarray K12_loss
        np.ndarray K21_loss

        dict knm_matrices
        dict knm_losses
        dict coupling_orders
