import numpy as np
cimport numpy as np
from ..cymath.homs cimport unm_workspace, unm_factor_store
from finesse.cymath.complex cimport complex_t
from finesse.cymath.complex cimport DenseZVector, DenseZMatrix
from finesse.simulations.base cimport NodeBeamParam
from cpython.ref cimport PyObject


cdef class Map:
    cdef:
        double[::1] x
        double[::1] y
        double[:, ::1] displacement # meters
        double[:, ::1] amplitude # 0 - 1

    cdef readonly:
        complex_t[:, ::1] z

    cpdef np.ndarray get_z(self, double k, double phase_factor)


cdef struct knm_map_workspace:
    bint first # Is this the first calculation of the map
    bint beam_is_changing # Should beam be recalculated
    bint map_is_changing # Should map be recalculated
    PyObject *obj # object for reference counting
    NodeBeamParam *q_from
    NodeBeamParam *q_to
    double* x # x coordinates
    double dx
    int Nx
    double* y # y coordinates
    double dy
    int Ny
    DenseZMatrix z # map values
    int Nm # number of modes
    complex_t* Un # complex_t[:, ::1]  (Nm, Nx)
    complex_t* Um # complex_t[:, ::1]  (Nm, Ny)
    complex_t* Un_ # complex_t[:, ::1]  (Nm, Nx)
    complex_t* Um_ # complex_t[:, ::1]  (Nm, Ny)
    complex_t* Unn_ # complex_t[:, :, ::1]  (Nm, Nm, Nx)
    complex_t* Umm_ # complex_t[:, :, ::1]  (Nm, Nm, Ny)
    complex_t* tmp  # complex_t[:, :, ::1]  (Nm, Nm, Ny)
    complex_t* K    # complex_t[:, :, :, ::1] (Nm, Nm, Nm, Nm)
    unm_workspace *uiws # input workspace for Unm calculations
    unm_factor_store *unm_i_factor_ws
    unm_workspace *uows # output workspace for Unm calculations
    unm_factor_store *unm_o_factor_ws


cdef set_knm_map_workspace(knm_map_workspace *ws, Map _map)
cdef init_knm_map_workspace(knm_map_workspace *ws, int Nm, NodeBeamParam *q_from, NodeBeamParam *q_to)
cdef free_knm_map_workspace(knm_map_workspace *ws)
