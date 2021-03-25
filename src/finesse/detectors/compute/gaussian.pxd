from finesse.cymath cimport complex_t
from finesse.components.modal.cavity cimport CavityWorkspace
from finesse.detectors.workspace cimport DetectorWorkspace
from finesse.simulations.base cimport NodeBeamParam

### Beam Property Detector ###


cpdef enum BeamProperty:
    SIZE = 0
    WAISTSIZE = 1
    DISTANCE = 2
    RAYLEIGH = 3
    GOUY = 4
    DIVERGENCE = 5
    ROC = 6
    Q = 7
    DEFOCUS = 8

cdef class BPDetectorWorkspace(DetectorWorkspace):
    cdef readonly:
        BeamProperty detecting

    cdef public:
        double nr
        bint q_as_bp # Whether to return q as a BeamParam or just complex_t

    cdef:
        complex_t* q # Pointer to the beam parameter entry in sim.trace


### Cavity Property Detector ###


cpdef enum CavityProperty:
    LENGTH = 0
    RTGOUY = 1
    LOSS = 2
    FINESSE = 3
    FSR = 4
    FWHM = 5
    POLE = 6
    MODESEP = 7
    EIGENMODE = 8
    STABILITY = 9
    RESOLUTION = 10
    W = 11
    W0 = 12
    Z = 13
    SOURCEROC = 14
    TAU = 15
    ABCD = 16

cdef class CPDetectorWorkspace(DetectorWorkspace):
    cdef readonly:
        CavityProperty detecting
        CavityWorkspace cav_ws

    cdef:
        # Pointer to the attribute of CavityWorkspace being detected
        double* target


cdef class CPDetectorModeWorkspace(DetectorWorkspace):
    cdef readonly:
        CavityProperty detecting

    cdef:
        # Pointer to eigenmode
        complex_t* q
        # Pointer to flag for whether cavity is stable in relevant plane
        bint* is_stable

    cdef public:
        double nr
        bint q_as_bp # Whether to return q as a BeamParam or just complex_t


### Astigmatism Detector ###


cdef class AstigmatismDetectorWorkspace(DetectorWorkspace):
    # Pointer to beam parameter entry in sim.trace
    cdef NodeBeamParam* q

    cdef readonly double initial


### Mode Mismatch Detector ###


cdef class ModeMismatchDetectorWorkspace(DetectorWorkspace):
    cdef readonly:
        double nr1
        double nr2

        int pscale

        bint is_changing
        cdef double initial
    cdef:
        # Pointers to beam parameter entries in sim.trace
        complex_t* q1
        complex_t* q2
        const double[:, ::1] abcd


### Accumulated Gouy Phase Detector ###


cdef class GouyDetectorWorkspace(DetectorWorkspace):
    # Array of pointers to gouy_[x|y] attribute of each space workspace
    cdef double** gouy_targets
    cdef Py_ssize_t Nspaces
