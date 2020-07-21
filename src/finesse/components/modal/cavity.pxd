from finesse.cymath cimport complex_t
from finesse.components.matrixfill cimport ElementWorkspace
from finesse.tracing.ctracer cimport TraceTree


cdef enum cavity_plane:
    X,
    Y


cdef class CavityWorkspace(ElementWorkspace):
    cdef readonly:
        # Round-trip ABCDs in both planes
        double[:, ::1] abcd_x
        double[:, ::1] abcd_y

        # Flag for whether the internal cavity tree is
        # in the changing forest of the simulation
        bint is_changing
        bint is_stable # is 0 < gx, gy < 1

        # Store both symbolic and numeric expressions for
        # the relevant cavity parameters - the symbolic
        # fields consist of only the changing symbols if any
        object sym_length
        double length
        bint length_is_changing

        object sym_loss
        double loss
        bint loss_is_changing

        object sym_finesse
        double finesse
        bint finesse_is_changing

        object sym_fsr
        double fsr
        bint fsr_is_changing

        object sym_fwhm
        double fwhm
        bint fwhm_is_changing

        object sym_tau
        double tau
        bint tau_is_changing

        object sym_pole
        double pole
        bint pole_is_changing

        # These parameters are dependent upon the round-trip ABCD
        # so are computed differently (via the cavity trace tree)
        # for efficiency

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
