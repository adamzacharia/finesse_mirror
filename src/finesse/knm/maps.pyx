from libc.string cimport memcpy, memset
import numpy as np
cimport numpy as np
import cython
from .integrators import (
    outer_conj_product,
    outer_conj_product_2,
    compute_map_scattering_coeffs_riemann_optimised,
)

from finesse import BeamParam
from finesse.utilities.maps import (
    overlap_curvature_coefficients,
    overlap_tilt_coefficients
)

from ..cymath.homs import HGModes
from ..cymath.homs cimport unm_ws_recache_from_bp, unm_factor_store_init
from ..cymath.complex cimport complex_t
from finesse.cymath.gaussbeam cimport bp_beamsize
from cpython.ref cimport Py_XINCREF, Py_XDECREF
from libc.stdlib cimport free, malloc


cdef class Map:
    """A simple class that stores a uniformly sampled grid of displacements
    and amplitude variations over some 2D space.

    The complex value of the map is described:

        z = amplitude * exp(1j * k * factor * displacement)

    Where k is the wavenumber for the wavelength being used, and factor is
    some arbitrary scaling factor. This scaling is 2 for reflections, and
    for transmission will be some difference in refractive index between the
    two surfaces. Multiple `z` arrays can be generated from the same maps.
    `z` arrays are generated using the `get_z` method.

    Parameters
    ----------
    x : double[::1]
        1D uniformally sample horizontal x array of size Nx

    y : double[::1]
        1D uniformally sample vertical y array of size Ny

    displacement : [double[:, ::1] | callable], optional
        2D array of size [Ny, Nx] which describes a displacement
        over the grid defined by x and y. Units of meters. If a
        callable is provided it should accept a `Model` argument
        and return a displacement array when called.

    amplitude : [double[:, ::1] | callable], optional
        2D array of size [Ny, Nx] which describes a amplitude
        over the grid defined by x and y. Units of meters. If a
        callable is provided it should accept a `Model` argument
        and return a displacement array when called.

    remove_tilts : bool
        When True any tilts present in the map will be removed when
        used during simulations. If a callable is specified for
        `displacement` then the tilts will be removed after each
        call.

    remove_curvatures : bool
        When True any curvatures present in the map will be
        removed when used during simulations. If a callable
        is specified for `displacement` then the tilts will
        be removed after each call.
    """
    def __init__(self, np.ndarray[double, ndim=1] x, np.ndarray[double, ndim=1] y, displacement = None,
        amplitude = None, remove_tilts=False, remove_curvatures=False):
        self.x = x.copy()
        self.y = y.copy()
        self.X, self.Y = np.meshgrid(x, y)
        # stop user from changing the dimensions of the grid
        self.x.setflags(write=False)
        self.y.setflags(write=False)
        self.X.setflags(write=False)
        self.Y.setflags(write=False)

        self.do_remove_tilts = remove_tilts
        self.do_remove_curvatures = remove_curvatures

        if displacement is None:
            self.displacement = np.zeros((y.size, x.size), dtype=float)
        elif callable(displacement):
            self.displacement = np.zeros((y.size, x.size), dtype=float)
            self.has_displacement_function = True
            self.displacement_function = displacement
        else:
            self.has_displacement_function = False
            self.displacement = displacement
            if x.size != self.displacement.shape[1] or y.size != self.displacement.shape[0]:
                raise RuntimeError("2D displacement data and x/y vector shape do not match")

        if amplitude is None:
            self.amplitude = np.ones((y.size, x.size), dtype=float)
        elif callable(amplitude):
            self.amplitude = np.ones((y.size, x.size), dtype=float)
            self.has_amplitude_function = True
            self.amplitude_function = amplitude
        else:
            self.has_amplitude_function = False
            self.amplitude = amplitude

            if x.size != self.amplitude.shape[1] or y.size != self.amplitude.shape[0]:
                raise RuntimeError("2D amplitude data and x/y vector shape do not match")

    def remove_tilts(self, spot_size : float):
        """Removes any tilts from the displacement map data.
        This corresponds to removing the linear term in the
        displacement data.

        Parameters
        ----------
        spot_size : float
            spot size to use for weighting during tilt removal

        Returns
        -------
        yaw, pitch : (float, float)
            Removed linear terms
        """
        x = np.asarray(self.x)
        y = np.asarray(self.y)
        disp = np.asarray(self.displacement)
        yaw, pitch = overlap_tilt_coefficients(x, y, disp, spot_size)
        # TODO make this more efficient, could do it with 1D arrays
        X, Y = np.meshgrid(x, y)
        disp -= (yaw * X + pitch * Y)
        return yaw, pitch

    def get_quadratic_terms(self, spot_size : float):
        """Returns the spot weighted x and y quadratic terms
        from the displacement map data. For a surface `z` this
        is:

        .. math::
            z(x,y) = a x^2 + b y^2

        It's common to want to get an equivalent curvature or thin-lens
        focal length for a map. The quadratic component can be related
        to the curvature on reflection as

        .. math::
            a = -\frac{1}{2 R}

        or a single pass of a thin lens

        .. math::
            a = -\frac{1}{2 f}

        Parameters
        ----------
        spot_size : float
            spot size to use for weighting during curvature removal

        Returns
        -------
        a, b : (float, float)
            Quadratic terms in x and y
        """
        x = np.asarray(self.x)
        y = np.asarray(self.y)
        disp = np.asarray(self.displacement)
        a, b = overlap_curvature_coefficients(x, y, disp, spot_size)
        return a, b

    def remove_curvatures(self, spot_size : float, mode : str):
        """Removes average weighted curvatures from the displacement map data.
        This corresponds to removing the quadratic term in the
        displacement data.

        Parameters
        ----------
        spot_size : float
            spot size to use for weighting during curvature removal
        mode : str
            Different options for curvatures removal are available
                * "average" : removes average of x and y curvatures
                * "astigmatic" : removes astigmatic x and y curvatures
        Returns
        -------
        x_curvature, y_curvature : (float, float)
            Removed spot weighted curvature in units of meters
        """
        x = np.asarray(self.x)
        y = np.asarray(self.y)
        disp = np.asarray(self.displacement)
        a, b = self.get_quadratic_terms(spot_size)
        if mode == "average":
            a = (a+b)/2
            b = a
        # TODO make this more efficient, could do it with 1D arrays
        X, Y = np.meshgrid(x, y)
        disp -= (a * X**2 + b * Y**2)
        return 1/(2*a), 1/(2*b)

    def get_z(self, double k, double phase_factor, model=None, weight_spot_size : float = None):
        # TODO this can all be made faster using Cython I'm sure
        # TODO sort out spot size
        cdef np.ndarray A = np.asarray(self.amplitude)
        cdef np.ndarray disp = np.asarray(self.displacement)

        # Update the displacements and amplitudes if they are set by
        # a callable function, which may or may not be changing, we do
        # not know currently
        if self.has_displacement_function:
            disp[:, :] = self.displacement_function(self, model)
            # if we have a callable for the displacement, we need to remove
            # any curvature and tilt as required, as a new map might have been
            # generated.
            if self.do_remove_tilts:
                if weight_spot_size is None:
                    raise RuntimeError("Weight spot size must be defined to remove tilts")
                self.remove_tilts(weight_spot_size)

            if self.do_remove_curvatures:
                if weight_spot_size is None:
                    raise RuntimeError("Weight spot size must be defined to remove curvatures")
                self.remove_curvatures(weight_spot_size, "average")

        if self.has_amplitude_function:
            A[:, :] = self.amplitude_function(self, model)

        # Make new array to write complex map data to and return it for user
        cdef np.ndarray z = np.empty((self.y.size, self.x.size), dtype=complex)
        np.exp(1j * k * phase_factor * disp, out=z)
        z *= A
        return z


def map_scattering_coefficients(
        q : BeamParam,
        int max_order,
        double[::1] x,
        double[::1] y,
        complex[:,::1] Z,
        bint reverse_gouy=False
    ):
    r"""Calculates the mode scattering coefficients up to some maximum mode order for a
    uniformly spaced 2-dimensional map. Essentially it is computing multiple overlap
    integrals between each input and output mode for some complex valued abberation map,
    Z.

    .. math::
        K_{abnm} = \iint^{\infty}_{-\infty} U_{nm}(x,y,q_{ix},q_{iy}) Z(x,y) U^*_{ab}(x,y,q_{ox},q_{oy}) \, dy \, dx

    - ab are the output mode indicies
    - nm are the input mode indicies

    Parameters
    ----------
    q : BeamParam
        Setting input and output complex beam parameters for overlap calcuations.
        Options are:
        - q : all input/output beam parameters are the same
        - (qx, qy) : astigmatic input/output beam parameters
        - (q_ix, q_iy, q_ox, q_oy) : general case, each x/y input/out can be different

    max_order : int
        Maximum order of mode scattering to compute up to.

    x, y : array[double]
        1-dimensional arrays specifying the x and y uniformally sampled axis for the map

    Z : array[complex]
        2-dimensional array describing the complex abberation being applied to some input
        beam. The shape of this array should be Z[Ny, Nx], where Ny and Nx are the number of
        y and x samples respectively.

    reverse_gouy : bool, optional
        If true, the gouy phase terms are removed from the scattering coefficients

    Returns
    -------
    K : array[complex]
        Coupling coefficients array with indexing (inx, outx, iny, outy)
        upto max_order input.

    Examples
    --------
    Same input and output beam parameter but computing the scattering
    from some arbitrary map:

        import finesse
        from finesse.knm.maps import map_scattering_coefficients
        import numpy as np

        maxtem = 10
        q = finesse.BeamParam(w0=1e-3, z=0)
        x = np.linspace(-4*q.w, 4*q.w, 201)
        y = np.linspace(-4*q.w, 4*q.w, 200)
        X, Y = np.meshgrid(x, y)
        # Mix of liner and quadratic phase terms to compute scattering coefficients for
        Z = np.exp(1j * 1e-6 * 2 * np.pi * (0.2*X + 0.1*Y + 1000*X**2 - 1000*Y**2) / 1064e-9)
        K = map_scattering_coefficients(q, maxtem, x, y, Z)
        print("HG 10 -> 30", K[1,3,0,0])
        print("HG 00 -> 00", K[0,0,0,0])
        print("HG 00 -> 21", K[0,2,0,1])

    Different input and output beam parameters. Here modelling mode mismatch
    between different beam parameters:

        qx1 = finesse.BeamParam(w0=1e-3, z=0)
        qy1 = qx1
        qx2 = finesse.BeamParam(w0=1.2e-3, z=0)
        qy2 = qx2

        Z = np.ones_like(Z)
        K = map_scattering_coefficients((qx1,qy1,qx2,qy2), maxtem, x, y, Z)
        print("HG 00 -> 20", K[0,2,0,0])
        print("HG 00 -> 00", K[0,0,0,0])
    """

    if not (Z.shape[0] == y.size and Z.shape[1] == x.size):  # map must be of shape (Ny, Nx)
        raise RuntimeError("Z must be of size [y.size, x.size]")
    try:
        # Have all four qs
        qix, qiy, qox, qoy = q
    except TypeError:
        # no len option? only q given
        qix = qiy = qox = qoy = q
    except ValueError:
        # wrong size,
        try:
            # only provide (qx, qy)
            qix, qiy = q
            qox, qoy = q
        except ValueError:
            # single q value but in list
            qix = qiy = qox = qoy = q[0]

    modes = tuple(
        (
            (n, m)
            for n in range(max_order + 1)
            for m in range(max_order + 1)
            if n + m <= max_order
        )
    )

    dx = x[1] - x[0]
    dy = y[1] - y[0]

    # astigmatic = (qix.q != qiy.q) or (qox.q != qoy.q)
    mismatched = (qix.q != qox.q) or (qiy.q != qoy.q)
    iHGs = HGModes(qix, qiy, modes, reverse_gouy=reverse_gouy)
    Uni, Umi = iHGs.compute_1d_modes(x, y)

    if mismatched:
        oHGs = HGModes(qox, qoy, modes, reverse_gouy=reverse_gouy)
        Uno, Umo = oHGs.compute_1d_modes(x, y)

    Nm = max_order + 1
    Umm_ = np.zeros((Nm, Nm, y.size), dtype=np.complex128)
    Unn_ = np.zeros((Nm, Nm, x.size), dtype=np.complex128)
    tmp = np.zeros((Nm, Nm, y.size), dtype=np.complex128)
    K = np.zeros((Nm, Nm, Nm, Nm), dtype=np.complex128)

    if mismatched:
        outer_conj_product_2(Umi, Umo, Umm_)
        outer_conj_product_2(Uni, Uno, Unn_)
    else:
        outer_conj_product(Umi, Umm_)
        outer_conj_product(Uni, Unn_)

    compute_map_scattering_coeffs_riemann_optimised(dx * dy, Z, Unn_, Umm_, tmp, K)

    return np.transpose(K, (1, 2, 0, 3))   # change to (inx, outx, iny, outy)


def scattering_coefficients_to_KnmMatrix(modes, K):
    """Converts a 4-D scattering coefficient array into a 2D KnmMatrix object to be used
    in simulations.

    Parameters
    ----------
    modes : tuple, array
        Array of 2D modes indicies (n,m) to specify the order in which they
        appear in the returned matrix.

    K : array
        4D array of coefficients indexed with [in_x, out_x, in_y, out_y]

    Returns
    -------
    Knm : KnmMatrix
        A KnmMatrix class representing a 2D scattering matrix for the requested
        modes.

    Examples
    --------
        import finesse
        from finesse.knm.maps import map_scattering_coefficients, scattering_coefficients_to_KnmMatrix
        import numpy as np

        # compute all scatterings up to maximum TEM order
        maxtem = 3
        q = finesse.BeamParam(w0=1e-3, z=0)
        x = np.linspace(-4*q.w, 4*q.w, 201)
        y = np.linspace(-4*q.w, 4*q.w, 200)
        X, Y = np.meshgrid(x, y)
        # Mix of liner and quadratic phase terms to compute scattering coefficients for
        Z = np.exp(1j * 1e-6 * 2 * np.pi * X / 1064e-9)
        K = map_scattering_coefficients(q, maxtem, x, y, Z)
        # Generate specific ordering of coefficients into a 2D matrix that can
        # be used in simulations for propagating and array of modes.
        modes = (
            (0,0),
            (1,0),
            (2,1),
        )
        Knm = scattering_coefficients_to_KnmMatrix(modes, K)
        # Propagate some mode amplitudes
        Knm.data @ [1, 0.1, 0]
        >>> array([9.99995641e-01+2.95261180e-04j,
                   9.99986923e-02+2.95261180e-03j,
                   4.23516474e-22+2.16840434e-20j])
    """
    from finesse.knm.matrix import KnmMatrix

    Nm = len(modes)
    assert K.ndim == 4
    _modes = np.array(modes, dtype=np.int32)
    Knm = np.zeros((Nm, Nm), dtype=complex)
    for i, (n, m) in enumerate(modes):
        for o, (a, b) in enumerate(modes):
            Knm[o, i] = K[n, a, m, b]
    return KnmMatrix.from_buffer(Knm, _modes)


@cython.boundscheck(False)
@cython.wraparound(False)
@cython.initializedcheck(False)
cdef void c_scattering_coefficients_to_KnmMatrix(
        int[:,::1] modes, Py_ssize_t Nm, complex_t *K, DenseZMatrix *out
    ) nogil:
    """Converts a 4-D scattering coefficient array into a 2D KnmMatrix object to be used
    in simulations.

    Parameters
    ----------
    modes : tuple, array
        Array of 2D modes indicies (n,m) to specify the order in which they
        appear in the returned matrix.

    Nm : int
        Number of modes computed in K

    K : *complex_t
        Flatten 4D array of coefficients [Nm, Nm, Nm, Nm]. Assumes same indexation as computed
        by compute_map_scattering_coeffs_riemann_optimised. Which of writing is [m, a, n, b]
        where (a,b) are the output and (n,m) are the input

    out : *DenseZMatrix
        A view to a KnmMatrix class' DenseZMatrix representing a 2D scattering matrix for
        the requested modes
    """
    cdef:
        Py_ssize_t i, o, n, m, a, b
    # We have a flat representation so need to multiply
    # by strides set by Nm
    for i in range(out.size2):
        n = modes[i, 0] * Nm*Nm
        m = modes[i, 1] * Nm*Nm*Nm
        for o in range(out.size1):
            a = modes[o, 0] * Nm
            b = modes[o, 1]
            out.ptr[o * out.size2 + i] = K[m + n + a + b]


cdef update_map_data_in_workspace(knm_map_workspace *ws):
    """For a given map workspace this method will recalculate the
    array used for integrations. This will call any map callable
    methods set.
    """

    cdef Py_ssize_t i, j
    cdef Map _map = <Map>ws.map_obj
    cdef complex[:, ::1] z = _map.get_z(
        ws.k, ws.phase_factor, <object>ws.model,
        # use average spot size
        0.5*(bp_beamsize(&ws.q_from.qx) + bp_beamsize(&ws.q_from.qy))
    )
    if z.shape[0] != ws.Ny or z.shape[1] != ws.Nx:
        raise RuntimeError(f"Updated map has wrong dimensions. Must be the same dimension as original map ({ws.Ny}, {ws.Nx})")
    # copy map data across to memory we have already allocated
    memcpy(ws.z, &z[0,0], sizeof(complex_t)*ws.Nx*ws.Ny)
    ws.new_map_data = True # set flag to recompute maps


cdef set_knm_map_workspace(object model, knm_map_workspace *ws, Map _map, double k, double phase_factor):
    """Set the knm map workspace to link to the Map object.
    Must call free_knm_map_workspace once finished to
    decrease reference count to _map.
    """
    assert(ws != NULL)
    assert(_map is not None)
    # Need to set as writeable to make a memoryview of array
    # not really a problem as this is just to stop the user
    # messing around with the values after they have been set
    _map.x.setflags(write=True)
    _map.y.setflags(write=True)
    cdef:
        double[::1] _x = _map.x
        double[::1] _y = _map.y
    _map.x.setflags(write=False)
    _map.y.setflags(write=False)

    ws.map_obj = <PyObject*>_map
    ws.new_map_data = True
    Py_XINCREF(ws.map_obj)
    ws.phase_factor = phase_factor
    ws.k = k
    ws.x = &_x[0]
    ws.y = &_y[0]
    ws.dx = abs(ws.x[1] - ws.x[0])
    ws.dy = abs(ws.y[1] - ws.y[0])
    ws.Nx = _map.x.size
    ws.Ny = _map.y.size
    # need reference to model so later we can update changing maps
    ws.model = <PyObject*>model
    # create empty array for storing data in
    cdef np.ndarray z = np.zeros((ws.Ny, ws.Nx), dtype=complex)
    cdef complex_t[:, ::1] _z = z
    ws.z_obj = <PyObject*>z
    # keep reference so array memory doesn't get
    # freed whilst we're using it
    Py_XINCREF(ws.z_obj)
    ws.z = &_z[0,0]
    ws.map_is_changing = _map.has_amplitude_function or _map.has_displacement_function


cdef init_knm_map_workspace(
        knm_map_workspace *ws,
        int Nm,
        NodeBeamParam *q_from,
        NodeBeamParam *q_to,
        bint flip_odd_x_output_modes
    ):
    """Allocates memory for map calculations. Must call
    free_knm_map_workspace once finished to release memory.

    Nm : int
        Number of 1D modes to compute, essentially maxtem+1
    """
    if Nm <= 0:
        raise RuntimeError(f"Nm <= 0")
    ws.Nm = Nm
    ws.Un = <complex_t*> malloc(Nm * ws.Nx * sizeof(complex_t))
    if not ws.Un:
        raise MemoryError()
    ws.Um = <complex_t*> malloc(Nm * ws.Ny * sizeof(complex_t))
    if not ws.Um:
        raise MemoryError()
    ws.Un_ = <complex_t*> malloc(Nm * ws.Nx * sizeof(complex_t))
    if not ws.Un_:
        raise MemoryError()
    ws.Um_ = <complex_t*> malloc(Nm * ws.Ny * sizeof(complex_t))
    if not ws.Um_:
        raise MemoryError()
    ws.Unn_ = <complex_t*> malloc(Nm * Nm * ws.Nx * sizeof(complex_t))
    if not ws.Unn_:
        raise MemoryError()
    ws.Umm_ = <complex_t*> malloc(Nm * Nm * ws.Ny * sizeof(complex_t))
    if not ws.Umm_:
        raise MemoryError()
    ws.tmp = <complex_t*> malloc(Nm * Nm * ws.Ny * sizeof(complex_t))
    if not ws.tmp:
        raise MemoryError()
    ws.K = <complex_t*> malloc(Nm * Nm * Nm * Nm * sizeof(complex_t))
    if not ws.K:
        raise MemoryError()
    ws.uiws = <unm_workspace*> malloc(sizeof(unm_workspace))
    if not ws.uiws:
        raise MemoryError()
    ws.uows = <unm_workspace*> malloc(sizeof(unm_workspace))
    if not ws.uows:
        raise MemoryError()
    ws.unm_i_factor_ws = <unm_factor_store*> malloc(sizeof(unm_factor_store))
    if not ws.unm_i_factor_ws:
        raise MemoryError()
    ws.unm_o_factor_ws = <unm_factor_store*> malloc(sizeof(unm_factor_store))
    if not ws.unm_o_factor_ws:
        raise MemoryError()

    ws.q_to = q_to
    ws.q_from = q_from

    unm_ws_recache_from_bp(ws.uiws, &ws.q_from.qx, &ws.q_from.qy)
    unm_ws_recache_from_bp(ws.uows, &ws.q_to.qx, &ws.q_to.qy)

    unm_factor_store_init(ws.unm_i_factor_ws, ws.uiws, Nm, Nm, True, False)
    # Only flip output x modes
    unm_factor_store_init(ws.unm_o_factor_ws, ws.uows, Nm, Nm, True, flip_odd_x_output_modes)
    # as all q values have been set we can compute
    # the map array and load it into the workspace
    update_map_data_in_workspace(ws)

cdef free_knm_map_workspace(knm_map_workspace *ws):
    Py_XDECREF(ws.map_obj)
    Py_XDECREF(ws.z_obj)
    if ws.Un:
        free(ws.Un)
    if ws.Un_:
        free(ws.Un_)
    if ws.Um:
        free(ws.Um)
    if ws.Um_:
        free(ws.Um_)
    if ws.Unn_:
        free(ws.Unn_)
    if ws.Umm_:
        free(ws.Umm_)
    if ws.tmp:
        free(ws.tmp)
    if ws.K:
        free(ws.K)
    if ws.unm_o_factor_ws:
        free(ws.unm_o_factor_ws)
    if ws.unm_i_factor_ws:
        free(ws.unm_i_factor_ws)
    if ws.uows:
        free(ws.uows)
    if ws.uiws:
        free(ws.uiws)
