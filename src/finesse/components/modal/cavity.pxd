from finesse.cymath cimport complex_t
from finesse.components.matrixfill cimport ElementWorkspace
from finesse.tracing.ctracer cimport TraceTree


cdef enum cavity_plane:
    X,
    Y


cdef class CavityWorkspace(ElementWorkspace):
    cdef readonly:
        double[:, ::1] abcd_x
        double[:, ::1] abcd_y

        bint is_changing
        bint is_stable

        # symbolic expressions
        object length
        object loss
        object finesse
        object fsr
        object fwhm
        object tau
        object pole

        # round-trip Gouy phase
        double rt_gouy_x
        double rt_gouy_y

        # mode separation frequency
        double Df_x
        double Df_y

        # eigenmode
        complex_t qx
        complex_t qy

        # resolution
        double Sx
        double Sy

        # stability (g-factor)
        double gx
        double gy

    cdef:
        TraceTree tree

    cdef void __update_geometric(self)

    cdef void update(self)
    cdef bint update_eigenmode(self, cavity_plane plane)
    cdef void update_stability(self, cavity_plane plane)
    cdef void update_rt_gouy(self, cavity_plane plane)
    cdef void update_Df(self, cavity_plane plane)
    cdef void update_S(self, cavity_plane plane)
