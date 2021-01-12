from finesse.cymath cimport complex_t
from finesse.cymath.homs cimport UnmPrecomputedData

from finesse.detectors.workspace cimport (
    DetectorWorkspace,
    MaskedDetectorWorkspace,
    OutputFuncWrapper,
)
from finesse.element cimport BaseCValues
from finesse.simulations.base cimport BaseSimulation
from finesse.frequency cimport frequency_info_t

cdef enum ScanningAxis:
    XAXIS,
    YAXIS

cdef class CameraWorkspace(MaskedDetectorWorkspace):
    cdef:
        BaseSimulation DC
        Py_ssize_t node_id

        UnmPrecomputedData upd

        # TODO (sjr) unm_cache can get pretty large in memory for high res.
        #            beam image + lots of modes
        #            - Is it possible to just store as 2D array where each element
        #              is a sum of unm for each mode? Seems mathematically possible
        #              as sum of products = product of sums, but gave different results
        #              when I tried it initially. Need to test again maybe. If this is
        #              do-able then this would drastically reduce mem. usage for high maxtem.
        complex_t[:, :, ::1] unm_cache
        double[:, ::1] phase_cache

        const double[::1] x_view
        const double[::1] y_view
        Py_ssize_t xpts
        Py_ssize_t ypts
        ScanningAxis scan_ax

        double nr

    # TODO (sjr) Make these just cdef and use them somehow in BaseSimulation
    #            after the _determine_changing_beam_params step
    #            -> this requires accessing the detector workspaces from the
    #               BaseSimulation though, which is currently not possible
    cpdef pre_compute_geometries(self, complex_t qx, complex_t qy)
    cpdef cache(self)

### CCD type camera workspaces ###

cdef class CCDWorkspace(CameraWorkspace):
    cdef:
        double[:, ::1] out


cdef class CCDLineWorkspace(CameraWorkspace):
    cdef:
        double[::1] out

# NOTE (sjr) Just here for completion / type checking, doesn't need to store anything
#            extra beyond CameraWorkspace as it just computes a single pixel intensity
cdef class CCDPixelWorkspace(CameraWorkspace):
    pass

### Field / complex camera type workspaces ###

cdef class ComplexCameraValues(BaseCValues):
    cdef public:
        double f

cdef class ComplexCameraWorkspace(CameraWorkspace):
    cdef:
        ComplexCameraValues v

cdef class FieldCameraWorkspace(ComplexCameraWorkspace):
    cdef:
        complex_t[:, ::1] out


cdef class FieldLineWorkspace(ComplexCameraWorkspace):
    cdef:
        complex_t[::1] out

# NOTE (sjr) Again just here for completion / type checking, doesn't need to store anything
#            extra beyond CameraWorkspace as it just computes a single pixel field
cdef class FieldPixelWorkspace(ComplexCameraWorkspace):
    pass
