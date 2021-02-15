#cython: boundscheck=False, wraparound=False, initializedcheck=False

## no bounds-checking performed on arrays / memoryviews
## no negative indexing of arrays
## no checks for memoryview initialisation on every access operation

"""
Functions for the computation of coupling coefficients. See :ref:`hom_couplings` for details
on how the coupling coefficients are computed in this sub-module.
"""

from cython.parallel import prange

from libc.stdlib cimport calloc, free
from libc.string cimport memset

cimport numpy as np
import numpy as np

from finesse.cymath.complex cimport complex_t, carg, conj, creal, cimag, csqrt # Standard complex.h functions
from finesse.cymath.complex cimport ceq, inverse_unsafe, crotate, crotate2, cpow_re, cnorm
from finesse.cymath.math cimport exp, sqrt, cos, sin # Standard math.h functions
from finesse.cymath.math cimport factorial, msign, nmin, nmax
from finesse.cymath.gaussbeam cimport gouy, waist_size, z_q, z_R
from finesse.cymath.homs cimport field_index

import copy


cdef class KnmMatrix:
    """
    Higher-Order-Mode scattering matrix container. Essentially a wrapper
    around a 2D NumPy array with methods for conveniently accessing specific
    couplings and plotting the matrix as a color-mesh.

    The underlying :class:`numpy.ndarray` object can be accessed via the ``data``
    attribute.

    Construction of KnmMatrix objects should, generally, not be performed manually. Objects
    of this type are the return type of the general scattering matrix computing routines,
    see :func:`.make_scatter_matrix`. To make a KnmMatrix object from a pre-existing
    matrix of complex coupling coefficients, use :meth:`.KnmMatrix.from_buffer`.

    Parameters
    ----------
    modes : array-like
        A 2D array, or memory-view to the array, of the mode indices
        associated with the scattering matrix.

    comp_name : str, optional; default: ""
        Name of the component associated with the matrix (if any).

    kdir : str, optional; default: ""
        A string representing the coupling direction of the matrix, e.g.
        "11" for a reflection at the first surface of a mirror-like optic.
    """

    def __init__(self, const int[:, ::1] modes, comp_name="", kdir=""):
        if modes.shape[0] == 0 and modes.shape[1] == 0:
            raise Exception(f"Empty mode list provided: {np.array(modes)}")

        if comp_name:
            self.name = f"{comp_name}.K{kdir}"
        else:
            self.name = f"K{kdir}"

        self.modes_view = modes
        matrix = np.eye(self.modes_view.shape[0], dtype=np.complex128)
        self.data = matrix
        self.data_view = self.data
        self.mtx.ptr = <complex_t*>&self.data_view[0,0]
        self.mtx.size1 = matrix.shape[0]
        self.mtx.size2 = matrix.shape[1]
        self.mtx.stride1 = matrix.strides[0]//sizeof(complex_t)
        self.mtx.stride2 = matrix.strides[1]//sizeof(complex_t)

    @staticmethod
    def from_buffer(
        np.ndarray[complex_t, ndim=2, mode='c'] buffer,
        const int[:, ::1] modes,
        **kwargs,
    ):
        """Construct a KnmMatrix object from a pre-existing 2D array buffer.

        This method is useful for creating KnmMatrix objects from scattering matrix
        data which have been computed externally (i.e. not via Finesse).

        Parameters
        ----------
        buffer : :class:`numpy.ndarray`
            A 2D array of complex values corresponding to the underlying
            buffer of scattering matrix data.

        modes : array-like
            A 2D array, or memory-view to the array, of the mode indices
            associated with the scattering matrix.

        kwargs : keyword arguments, optional
            Additional args to pass to constructor of KnmMatrix.

        Returns
        -------
        kmat : :class:`.KnmMatrix`
            The KnmMatrix wrapper around the array buffer.
        """
        cdef Py_ssize_t N = modes.shape[0]
        if buffer[:].shape[0] != N or buffer[:].shape[1] != N:
            bshape = (buffer[:].shape[0], buffer[:].shape[1])
            raise ValueError(
                f"Error in KnmMatrix.from_buffer:\n"
                f"    Shape of matrix buffer {bshape} inconsistent "
                f"with number of modes ({N})"
            )

        cdef KnmMatrix kmat = KnmMatrix(modes, **kwargs)
        kmat.data = buffer
        kmat.data_view = buffer
        kmat.mtx.ptr = <complex_t*>&kmat.data_view[0,0]
        kmat.mtx.size1 = kmat.data_view.shape[0]
        kmat.mtx.size2 = kmat.data_view.shape[1]
        kmat.mtx.stride1 = kmat.data_view.strides[0]//sizeof(complex_t)
        kmat.mtx.stride2 = kmat.data_view.strides[1]//sizeof(complex_t)
        return kmat

    def __str__(self):
        cdef:
            Py_ssize_t i, j
            int n1, m1, n2, m2
            Py_ssize_t N = self.modes_view.shape[0]

        s = ""
        for i in range(N):
            n1 = self.modes_view[i][0]
            m1 = self.modes_view[i][1]
            for j in range(N):
                n2 = self.modes_view[j][0]
                m2 = self.modes_view[j][1]

                s += (f"{self.name}[{j}][{i}]: {n1} {m1} "
                      f"-> {n2} {m2} = {self.data_view[j][i]}\n")

        return s

    cdef (Py_ssize_t, Py_ssize_t) field_indices_from(self, key):
        cdef:
            Py_ssize_t i = 0
            Py_ssize_t j = 0
            int n1, m1, n2, m2
            Py_ssize_t N = self.modes_view.shape[0]

            Py_ssize_t key_size
            str skey
            str mode1, mode2
            list smodes

        if isinstance(key, str):
            skey = "".join(key.split()) # strip all whitespace from the key
            key_size = len(skey)
            smodes = skey.split("->")
            if not smodes or len(smodes) > 2:
                i = j = N
            else:
                # Key is a str of format "nmn'm'"
                if len(smodes) == 1:
                    if key_size != 4:
                        i = j = N
                    else:
                        mode1, mode2 = smodes[0][:2], smodes[0][2:]

                # Key is a str of format "nm->n'm'"
                elif len(smodes) == 2:
                    if key_size != 6:
                        i = j = N
                    else:
                        mode1, mode2 = smodes

                if not i and not j:
                    # Have to convert to python int class
                    # first before setting C ints
                    nn1 = int(mode1[0])
                    mm1 = int(mode1[1])
                    nn2 = int(mode2[0])
                    mm2 = int(mode2[1])
                    n1 = nn1
                    m1 = mm1
                    n2 = nn2
                    m2 = mm2

                    i = field_index(n1, m1, self.modes_view)
                    j = field_index(n2, m2, self.modes_view)

        else:
            key_size = len(key)
            if key_size == 2: # getting [i, j] element directly
                i, j = key
            elif key_size == 4: # getting nm -> n'm' coupling
                n1, m1, n2, m2 = key

                i = field_index(n1, m1, self.modes_view)
                j = field_index(n2, m2, self.modes_view)
            else:
                i = j = N

        return i, j

    def __getitem__(self, key):
        cdef:
            Py_ssize_t i, j
            Py_ssize_t N = self.modes_view.shape[0]

        i, j = self.field_indices_from(key)

        if i >= N or j >= N:
            raise ValueError(f"Invalid or non-existent key {key}")

        return self.data_view[j][i]

    def get(self, key, default=None):
        """Retrieves the coupling coefficient corresponding to the `key`, returning
        `default` if this `key` is invalid.

        Parameters
        ----------
        key : str or integer sequence
            A string of the format:

                - "nm->n'm'" or,
                - "nmn'm'",

            where n, m, n' and m' are all convertible to integers

            Or an integer sequence of:

                - length 2 -- i.e. an i, j pair corresponding to the field indices.
                - or length 4 -- i.e. a n1, m1, n2, m2 coupling.

        default : Any, optional
            The default value returned if the `key` is invalid.

        Returns
        -------
        out : complex
            The value of the coupling coefficient associated with `key`.
        """
        cdef:
            Py_ssize_t i, j
            Py_ssize_t N = self.modes_view.shape[0]

        i, j = self.field_indices_from(key)

        if i >= N or j >= N:
            return default

        return self.data_view[j][i]

    cdef complex_t coupling(self, int n1, int m1, int n2, int m2) nogil:
        cdef:
            Py_ssize_t i = field_index(n1, m1, self.modes_view)
            Py_ssize_t j = field_index(n2, m2, self.modes_view)

        return self.data_view[j][i]

    def plot(self, mode="amplitude", log=False, cmap=None, show=True, filename=None):
        """Plots the coupling coefficient matrix as a color-mesh.

        Parameters
        ----------
        mode : str, optional
            Specifier for which attribute of the coupling coefficient to
            plot. This can be one of ('amplitude', 'phase', 'real', 'imag').
            Defaults to 'amplitude'.

        cmap : str, matplotlib colormap, optional
            Colormap to use. Defaults to the default colormap loaded in
            matplotlib.rcParams.

        show : bool, optional
            Whether to show plot or not. Defaults to true.

        filename : str, path, optional
            The name of a file to save the figure to. Defaults to None so
            that no file is saved.

        Returns
        -------
        fig : matplotlib figure
            A handle to the figure.
        """
        import matplotlib.pyplot as plt
        import matplotlib.colors as colors
        from finesse.plotting.tools import add_colorbar

        knm = self.data[:]

        fig = plt.figure()

        ax = fig.add_subplot(111)

        if mode == "amplitude":
            func = np.abs
            label = "abs"
        elif mode == "phase":
            func = np.angle
            label = "phase"
        elif mode == "real":
            func = np.real
            label = "real"
        elif mode == "imag":
            func = np.imag
            label = "imag"
        else:
            raise ValueError(f"Invalid mode={mode} argument. Must be one of "
                             "'amplitude', 'phase', 'real' or 'imag'.")

        if log:
            if mode != "amplitude":
                raise ValueError(
                    f"Logarithmic scaling only supported for amplitude mode."
                )

            norm = colors.LogNorm()
            # Make sure any zero couplings get displayed as black rather than white
            cmap_handle = copy.copy(plt.cm.get_cmap(cmap))
            cmap_handle.set_bad((0,0,0))
        else:
            norm = None
            cmap_handle = cmap

        cax = ax.pcolormesh(func(knm), cmap=cmap_handle, norm=norm)
        add_colorbar(cax, label=label)

        numrows, numcols = knm.shape

        hom_ticks = []
        for i in range(self.modes_view.shape[0]):
            hom_ticks.append(f"{self.modes_view[i][0]}{self.modes_view[i][1]}")

        A = np.arange(1, self.modes_view.shape[0] + 1) - 0.5
        ax.set_xticks(A)
        ax.set_yticks(A)
        ax.set_xticklabels(hom_ticks)
        ax.set_yticklabels(hom_ticks)

        ax.set_xlim(None, np.max(A) + 0.5)
        ax.set_ylim(None, np.max(A) + 0.5)

        def format_coord(x, y):
            col = int(np.floor(x))
            row = int(np.floor(y))

            if col >= 0 and col < numcols and row >= 0 and row < numrows:
                z = knm[row, col]
                return (
                    f"nm={hom_ticks[col]}, n'm'={hom_ticks[row]}, z={z:.4g}"
                    f" -> {label}(z) = {func(z):.4g}"
                )

            return None

        ax.format_coord = format_coord

        fig.tight_layout()

        if filename is not None:
            fig.savefig(filename)

        if show:
            plt.show()

        return fig


cpdef make_unscaled_X_scatter_knm_matrix(int[:, ::1] modes):
    """ This method returns an unscaled KnmMatrix object that represents
    a distortion from the integral:

    iint_inf U_nm(x,y) x U_n'm'(x,y) dx dy

    This essentially scatters modes by mode index n ± 1. There are some scalings
    proportional to w(x)*exp(±1j*Gouy(z)) missing as these can be applied as single
    scalars in addition to this matrix if needed.

    Returns
    -------
    KnmMatrix
    """
    cdef i, j, n_, m_, n, m
    k_yaw = KnmMatrix.from_buffer(
        np.zeros((modes.shape[0],modes.shape[0]), dtype=np.complex128),
        modes
    )
    i = j = -1
    for n_, m_ in modes: # from
        i += 1
        j = -1
        for n, m in modes: # to
            j += 1
            if m == m_:
                if n + 1 == n_:
                    # matrix is hermitian
                    k_yaw.data[j, i] = np.sqrt(n+1)/2
                    k_yaw.data[i, j] = np.sqrt(n+1)/2
                
    return k_yaw


cpdef make_unscaled_Y_scatter_knm_matrix(int[:, ::1] modes):
    """ This method returns an unscaled KnmMatrix object that represents
    a distortion from the integral:

    iint_inf U_nm(x,y) y U_n'm'(x,y) dx dy

    This essentially scatters modes by mode index m ± 1. There are some scalings
    proportional to w(x)*exp(±1j*Gouy(z)) missing as these can be applied as single
    scalars in addition to this matrix if needed.

    Returns
    -------
    KnmMatrix
    """
    cdef i, j, n_, m_, n, m
    cdef KnmMatrix k = KnmMatrix.from_buffer(
        np.zeros((modes.shape[0],modes.shape[0]), dtype=np.complex128),
        modes
    )
    i = j = -1
    for n_, m_ in modes: # from
        i += 1
        j = -1
        for n, m in modes: # to
            j += 1
            if n == n_:
                if m + 1 == m_:
                    # matrix is hermitian
                    k.data[j, i] = np.sqrt(m+1)/2
                    k.data[i, j] = np.sqrt(m+1)/2
                
    return k


cdef void knm_ws_init(
    KnmWorkspace* kws,
    complex_t q1,
    complex_t q2,
    double beta,
    double beta_factor,
    double nr,
    double lambda0,
    int maxtem,
    bint is_mismatch_changing=True,
    bint is_alignment_changing=False
) nogil:
    kws.nr = nr
    kws.lambda0 = lambda0
    kws.beta_factor = beta_factor
    kws.is_mm_changing = is_mismatch_changing
    kws.is_alignment_changing = is_alignment_changing

    kws.cpow_cache_size = maxtem + 1
    kws.F_pow_cache = <complex_t*> calloc(kws.cpow_cache_size, sizeof(complex_t))
    kws.FS_pow_cache = <complex_t*> calloc(kws.cpow_cache_size, sizeof(complex_t))
    kws.X_pow_cache = <complex_t*> calloc(kws.cpow_cache_size, sizeof(complex_t))
    kws.XS_pow_cache = <complex_t*> calloc(kws.cpow_cache_size, sizeof(complex_t))

    # Compute all of the workspace parameters - i.e. both mismatch
    # and misalignment terms, as well as other quantities like the
    # Gouy phases of q1, q2 required for reverse Gouy operations
    knm_ws_recompute(kws, q1, q2, beta)

cdef void knm_ws_free(KnmWorkspace* kws) nogil:
    if kws.F_pow_cache != NULL: free(kws.F_pow_cache)
    if kws.FS_pow_cache != NULL: free(kws.FS_pow_cache)
    if kws.X_pow_cache != NULL: free(kws.X_pow_cache)
    if kws.XS_pow_cache != NULL: free(kws.XS_pow_cache)

cdef void knm_ws_reset_mm_cpow_caches(KnmWorkspace* kws) nogil:
    cdef Py_ssize_t i

    memset(kws.F_pow_cache, 0, kws.cpow_cache_size * sizeof(complex_t))
    memset(kws.FS_pow_cache, 0, kws.cpow_cache_size * sizeof(complex_t))
    kws.F_pow_cache[0] = 1.0 + 0.0j
    kws.FS_pow_cache[0] = 1.0 + 0.0j

    if not kws.matched:
        for i in range(1, kws.cpow_cache_size):
            kws.F_pow_cache[i] = kws.F * kws.F_pow_cache[i - 1]
            kws.FS_pow_cache[i] = kws.FS * kws.FS_pow_cache[i - 1]

cdef void knm_ws_reset_alignment_cpow_caches(KnmWorkspace* kws) nogil:
    cdef Py_ssize_t i

    memset(kws.X_pow_cache, 0, kws.cpow_cache_size * sizeof(complex_t))
    memset(kws.XS_pow_cache, 0, kws.cpow_cache_size * sizeof(complex_t))
    kws.X_pow_cache[0] = 1.0 + 0.0j
    kws.XS_pow_cache[0] = 1.0 + 0.0j

    if not kws.aligned:
        for i in range(1, kws.cpow_cache_size):
            kws.X_pow_cache[i] = kws.X * kws.X_pow_cache[i - 1]
            kws.XS_pow_cache[i] = kws.XS * kws.XS_pow_cache[i - 1]

cdef inline bint knm_ws_is_changing(KnmWorkspace* kws) nogil:
    return kws.is_mm_changing or kws.is_alignment_changing

cdef void knm_ws_recompute(KnmWorkspace* kws, complex_t q1, complex_t q2, double beta) nogil:
    knm_ws_recompute_mismatch(kws, q1, q2)
    knm_ws_recompute_misalignment(kws, beta)

cdef void knm_ws_recompute_mismatch(KnmWorkspace* kws, complex_t q1, complex_t q2) nogil:
    cdef:
        double zr
        complex_t K

    kws.q1 = q1
    kws.q2 = q2

    kws.gouy1 = gouy(q1)
    kws.gouy2 = gouy(q2)

    kws.matched = ceq(q1, q2)
    if kws.matched:
        kws.K_conj = COMPLEX_0
        kws.k1 = 1.0 + 0.0j
        kws.K0 = 0.0
        kws.FS = COMPLEX_0
        kws.F = COMPLEX_0
    else:
        zr = 1.0 / cimag(q2)

        # K is the mismatch parameter
        K = 0.5 * zr * ((cimag(q1) - cimag(q2)) + (creal(q1) - creal(q2)) * 1.0j)
        kws.K_conj = conj(K)
        # The X, XS variables contain a 1/sqrt(1+K*) factor, this
        # is computed here then applied to kws.X, kws.XS later
        kws.k1 = inverse_unsafe(csqrt(1.0 + kws.K_conj))
        kws.K0 = 2.0 * creal(K)

        kws.F = 0.5 * kws.K_conj
        kws.FS = 0.5 * K / (1.0 + kws.K0)

    knm_ws_reset_mm_cpow_caches(kws)

cdef void knm_ws_recompute_misalignment(KnmWorkspace* kws, double beta) nogil:
    cdef:
        double Theta, gg0, z2z0
        complex_t x1, x2

    kws.gamma = kws.beta_factor * beta
    kws.aligned = kws.gamma == 0.0
    if kws.aligned:
        kws.X = COMPLEX_0
        kws.XS = COMPLEX_0
        kws.ex = COMPLEX_0

        # These won't be used when system is aligned but here they
        # will be initialised to correct corresponding values in
        # case they get accessed accidentally at some point
        kws.ex_cos_phase = 1.0
        kws.ex_sin_phase = 0.0
    else:
        # TODO (sjr) The following should also include lateral displacement
        #            terms from Bayer-Helms (in X, XS, ex variables), see
        #            Issue #238 which tracks this

        # The divergence angle of the second mode
        Theta = waist_size(kws.q2, kws.nr, kws.lambda0) / z_R(kws.q2)
        # this gives the factor (gamma / w0) * zr
        gg0 = kws.gamma / Theta
        z2z0 = z_q(kws.q2) / z_R(kws.q2)

        x1 = z2z0 - 1.0j
        x2 = z2z0 + (1.0 + 2.0 * kws.K_conj) * 1.0j

        # Here we have X  = (gamma / w0) * zr * (z2 / zr +i*(1 + 2K*)) * 1/sqrt(1 + K*)
        #                 = (gamma / w0) * (z2 + i*zr*(1 + 2K*)) / sqrt(1 + K*)
        kws.X = gg0 * x2 * kws.k1
        # And Xbar = (gamma / w0) * zr * (z2 / zr - i) * 1/sqrt(1 + K*)
        #          = (z2 - i*zr) * (gamma / w0) / sqrt(1 + K*)
        kws.XS = gg0 * x1 * kws.k1
        # This is the exponent of the E^(x) equation seen in Bayer-Helms...
        kws.ex = 0.5 * kws.XS * kws.X

        # and these correspond to the imag term of E^(x)
        # i.e. exp(-ex) = exp(-Re(ex)) * exp(-i*Im(ex))
        #               = exp(-Re(ex)) * (cos(Im(ex)) - i*sin(Im(ex)))
        # we pre-calculate these for efficiency so that crotate2 can be used in k_mm
        kws.ex_cos_phase = cos(cimag(kws.ex))
        kws.ex_sin_phase = -sin(cimag(kws.ex))

    knm_ws_reset_alignment_cpow_caches(kws)


cdef complex_t rev_gouy(
    complex_t k,
    int n1, int m1, int n2, int m2,
    KnmWorkspace* kws_x, KnmWorkspace* kws_y,
) nogil:
    cdef:
        double phase1, phase2

    phase1 = (n1 + 0.5) * kws_x.gouy1 + (m1 + 0.5) * kws_y.gouy1
    phase2 = (n2 + 0.5) * kws_x.gouy2 + (m2 + 0.5) * kws_y.gouy2

    return crotate(k, phase2 - phase1)


cdef complex_t S_g(KnmWorkspace* kws, int m1, int m2) nogil:
    cdef:
        int s1, s2
        complex_t z, z1, z2
        complex_t nom1, nom2
        double denom1, denom2
        int i, j, k # loop indices

        complex_t X = kws.X
        complex_t XS = kws.XS
        complex_t F = kws.F
        complex_t FS = kws.FS

    if m1 == 0 or m1 == 1:
        s1 = 0
    else:
        if m1 % 2: # m1 odd
            s1 = int((m1 - 1) / 2)
        else: # m1 even
            s1 = int(m1 / 2)

    if m2 == 0 or m2 == 1:
        s2 = 0
    else:
        if m2 % 2: # m2 odd
            s2 = int((m2 - 1) / 2)
        else: # m2 even
            s2 = int(m2 / 2)

    z = COMPLEX_0
    for i in range(1 + s1):
        for j in range(1 + s2):
            nom1 = kws.XS_pow_cache[m1 - 2 * i] * kws.X_pow_cache[m2 - 2 * j]
            if nom1 == COMPLEX_0:
                continue

            denom1 = (
                factorial(m1 - 2 * i) *
                factorial(m2 - 2 * j)
            )
            z1 = nom1 * msign(i) / denom1
            z2 = COMPLEX_0
            for k in range(1 + nmin(i , j)):
                nom2 = kws.FS_pow_cache[i - k] * kws.F_pow_cache[j - k]
                if nom2 == COMPLEX_0:
                    continue

                denom2 = (
                    factorial(2 * k) *
                    factorial(i - k) *
                    factorial(j - k)
                )
                z2 += nom2 * msign(k) / denom2

            z += z1 * z2

    return z


cdef complex_t S_u(KnmWorkspace* kws, int m1, int m2) nogil:
    cdef:
        int s3, s4
        complex_t z, z1, z2
        complex_t nom1, nom2
        double denom1, denom2
        int i, j, k # loop indices

        complex_t X = kws.X
        complex_t XS = kws.XS
        complex_t F = kws.F
        complex_t FS = kws.FS

    if m1 == 0 or m2 == 0:
        return COMPLEX_0

    if m1 == 1 or m1 == 2:
        s3 = 0
    else:
        if m1 % 2: # m1 odd -> (m1 - 1) even
            s3 = int((m1 - 1) / 2)
        else: # m1 even -> (m1 - 1) odd
            s3 = int((m1 - 2) / 2)

    if m2 == 1 or m2 == 2:
        s4 = 0
    else:
        if m2 % 2: # m2 odd -> (m2 -1) even
            s4 = int((m2 - 1) / 2)
        else:
            s4 = int((m2 - 2) / 2)

    z = COMPLEX_0
    for i in range(1 + s3):
        for j in range(1 + s4):
            nom1 = kws.XS_pow_cache[m1 - 2 * i - 1] * kws.X_pow_cache[m2 - 2 * j - 1]
            if nom1 == COMPLEX_0:
                continue

            denom1 = factorial(m1 - 2 * i - 1) * factorial(m2 - 2 * j - 1)
            z1 = nom1 * msign(i) / denom1
            z2 = COMPLEX_0
            for k in range(1 + nmin(i, j)):
                nom2 = kws.FS_pow_cache[i - k] * kws.F_pow_cache[j - k]
                if nom2 == COMPLEX_0:
                    continue

                denom2 = (
                    factorial(2 * k + 1) *
                    factorial(i - k) *
                    factorial(j - k)
                )
                z2 += nom2 * msign(k) / denom2

            z += z1 * z2

    return z


cdef complex_t k_mm(
    int m1, int m2,
    KnmWorkspace* kws,
) nogil:
    cdef:
        double out1
        complex_t out2
        complex_t sg, su

    out1 = msign(m2)
    if kws.matched:
        out2 = sqrt(factorial(m1) * factorial(m2))
    else:
        out2 = (
            cpow_re(1.0 + kws.K_conj, 0.5 * (-m1 - m2 -1)) *
            sqrt(factorial(m1) * factorial(m2) * (1 + kws.K0)**(m1 + 0.5))
        )

    sg = S_g(kws, m1, m2)
    su = S_u(kws, m1, m2)

    if kws.aligned:
        return out1 * out2 * (sg - su)

    # See comments at end of knm_ws_recompute_mismatch for description
    return out1 * exp(-creal(kws.ex)) * crotate2(
        out2 * (sg - su), kws.ex_cos_phase, kws.ex_sin_phase
    )


cdef complex_t k_nmnm(
    int n1, int m1,
    int n2, int m2,
    KnmWorkspace* kws_x, KnmWorkspace* kws_y,
) nogil:
    cdef:
        complex_t z1, z2

    if kws_x.aligned and kws_y.aligned:
        if kws_x.matched and kws_y.matched:
            if n1 == n2 and m1 == m2:
                return 1.0 + 0.0j
            else:
                return 0.0 + 0.0j

    z1 = k_mm(n1, n2, kws_x)
    z2 = k_mm(m1, m2, kws_y)

    return z1 * z2


cdef void _bayer_helms_outer_loop(
    complex_t[:, ::1] out,
    const int[:, ::1] homs,
    KnmWorkspace* kws_x, KnmWorkspace* kws_y,
    Py_ssize_t outer_index,
    Py_ssize_t N
) nogil:
    cdef:
        Py_ssize_t n1, n2, m1, m2
        Py_ssize_t i = outer_index
        Py_ssize_t j

    n1 = homs[i][0]
    m1 = homs[i][1]
    for j in range(N):
        n2 = homs[j][0]
        m2 = homs[j][1]
        out[j][i] = k_nmnm(
            n1, m1, n2, m2, kws_x, kws_y
        )


##### C functions for use by connector workspaces in #####
##### computing and modifying scattering matrices    #####


cdef void compute_knm_matrix_bh(
    KnmWorkspace* kws_x, KnmWorkspace* kws_y,
    const int[:, ::1] homs,
    complex_t[:, ::1] out,
    int parallel=0,
):
    """Compute a Bayer-Helms scattering matrix."""
    cdef:
        Py_ssize_t N = homs.shape[0]
        Py_ssize_t i

    # Single-threaded execution when parallelisation is
    # explicitly turned off or number of modes less than
    # threshold if running in auto-parallel mode
    if parallel == -1 or (not parallel and N < 50):
        for i in range(N):
            _bayer_helms_outer_loop(out, homs, kws_x, kws_y, i, N)
    # And multi-threaded if parallelisation explicitly
    # switched on or number of modes is greater than threshold
    # if running in auto-parallel mode
    else:
        for i in prange(N, nogil=True, schedule="static"):
            _bayer_helms_outer_loop(out, homs, kws_x, kws_y, i, N)


cdef void zero_tem00_phase(
    const complex_t[:, ::1] knm_mat,
    complex_t[:, ::1] out
) nogil:
    """Rotates all coupling coefficients in the matrix `knm_mat`
    by the phase of the zeroth (00 -> 00) coupling coefficient.

    This has the effect of zeroing the phase of the 00 -> 00 coupling
    coefficient, resulting in cavities being resonant for the 00 mode
    by default if this function (along with zeroing of space Gouy phase
    for 00 mode) is applied."""
    cdef:
        Py_ssize_t i, j
        Py_ssize_t N = knm_mat.shape[0]
        double phase_k0000 = carg(knm_mat[0][0])
        double cph = cos(phase_k0000)
        double sph = -sin(phase_k0000)

    for i in range(N):
        for j in range(N):
            out[i][j] = crotate2(knm_mat[i][j], cph, sph)


cdef void flip_odd_horizontal(
    const complex_t[:, ::1] knm_mat,
    const int[:, ::1] homs,
    complex_t[:, ::1] out
) nogil:
    """Flips the sign of all odd couplings in the sagittal plane."""
    cdef:
        Py_ssize_t i, j
        int n2
        Py_ssize_t N = knm_mat.shape[0]

    for i in range(N):
        for j in range(N):
            n2 = homs[j][0]

            if msign(n2) == -1:
                out[j][i] = -knm_mat[j][i]


cdef void reverse_gouy_phases(
    const complex_t[:, ::1] knm_mat,
    const int[:, ::1] homs,
    KnmWorkspace* kws_x, KnmWorkspace* kws_y,
    complex_t[:, ::1] out
) nogil:
    """
    Adjust the phase of all coupling coefficients in the matrix `knm_mat` with
    respect to the Gouy phases.

    This is required for :math:`k_{nmn'm'}` calculations because in Finesse the Gouy phase
    is added explicitly to the amplitude coefficients in a :class:`.Space` whereas
    the coupling coefficients are derived using a formula in which the Gouy phase
    resides in the equation for the spatial profile.
    """
    cdef:
        Py_ssize_t i, j
        int n1, m1, n2, m2
        Py_ssize_t N = knm_mat.shape[0]

    for i in range(N):
        n1 = homs[i][0]
        m1 = homs[i][1]
        for j in range(N):
            n2 = homs[j][0]
            m2 = homs[j][1]

            out[j][i] = rev_gouy(
                knm_mat[j][i],
                n1, m1, n2, m2,
                kws_x, kws_y,
            )


cdef void knm_loss(
    const complex_t[:, ::1] knm_mat,
    double[::1] out
) nogil:
    """Computes total scattering losses from each mode (n, m)
    to all mode couplings."""
    cdef:
        Py_ssize_t i, j
        Py_ssize_t N = knm_mat.shape[0]

    for i in range(N):
        for j in range(N):
            out[i] -= cnorm(knm_mat[j][i])


##### Python functions for computing generic scattering matrices #####
##### not associated with any component or workspace             #####

def compute_bayerhelms_coeff(
    qx1, qx2, qy1, qy2,
    double xgamma, double ygamma,
    int n1, int m1, int n2, int m2,
    double nr=1.0, double wavelength=1064e-9,
):
    """Computes the coupling coefficient, via Bayer-Helms :cite:`BayerHelms`,
    from mode (n1, m1) -> mode (n2, m2).

    .. note::

        Use :func:`.make_bayerhelms_matrix` to compute a scattering matrix of these
        coefficients rather than calling this function in a loop.

    Parameters
    ----------
    qx1 : :class:`.BeamParam` or complex
        Input beam parameter in the tangential plane.

    qx2 : :class:`.BeamParam` or complex
        Output beam parameter in the tangential plane.

    qy1 : :class:`.BeamParam` or complex
        Input beam parameter in the sagittal plane.

    qy2 : :class:`.BeamParam` or complex
        Output beam parameter in the sagittal plane.

    xgamma : float
        Misalignment angle in the tangential plane (in radians).

    ygamma : float
        Misalignment angle in the sagittal plane (in radians).

    n1 : int
        Input tangential mode index.

    m1 : int
        Input sagittal mode index.

    n2 : int
        Output tangential mode index.

    m2 : int
        Output sagittal mode index.

    nr : float, optional; default: 1.0
        Refractive index of the associated medium.

    wavelength : float, optional; default: 1064 nm
        Wavelength of the beam (in metres).

    Returns
    -------
    coeff : complex
        The complex coupling coefficient for the specified mode coupling.
    """
    cdef:
        KnmWorkspace kws_x
        KnmWorkspace kws_y
        int maxtem = nmax(n1 + m1, n2 + m2)

    knm_ws_init(&kws_x, qx1, qx2, xgamma, 1.0, nr, wavelength, maxtem)
    knm_ws_init(&kws_y, qy1, qy2, ygamma, 1.0, nr, wavelength, maxtem)

    cdef complex_t coeff = k_nmnm(n1, m1, n2, m2, &kws_x, &kws_y)

    knm_ws_free(&kws_x)
    knm_ws_free(&kws_y)

    return coeff


def make_bayerhelms_matrix(
    qx1, qx2, qy1, qy2,
    double xgamma, double ygamma,
    double nr=1.0, double wavelength=1064e-9,
    parallel="auto",
    **mode_selection_kwargs,
):
    """Constructs and computes a coupling coefficient scattering
    matrix using the Bayer-Helms :cite:`BayerHelms` analytic
    formalism.

    See the function :func:`.make_modes` for the arguments which
    should be passed via `mode_selection_kwargs`.

    Parameters
    ----------
    qx1 : :class:`.BeamParam` or complex
        Input beam parameter in the tangential plane.

    qx2 : :class:`.BeamParam` or complex
        Output beam parameter in the tangential plane.

    qy1 : :class:`.BeamParam` or complex
        Input beam parameter in the sagittal plane.

    qy2 : :class:`.BeamParam` or complex
        Output beam parameter in the sagittal plane.

    xgamma : float
        Misalignment angle in the tangential plane (in radians).

    ygamma : float
        Misalignment angle in the sagittal plane (in radians).

    nr : float, optional; default: 1.0
        Refractive index of the associated medium.

    wavelength : float, optional; default: 1064 nm
        Wavelength of the beam (in metres).

    parallel : str, optional; default: "auto"
        Whether to enable multi-threaded execution via OpenMP. Defaults
        to "auto" so that parallel execution occurs only when the number
        of modes is high enough. Options are "auto", "on" or "off". Any
        other value will result in falling back to default of "auto".

        Passing "on" means multi-threading is switched on regardless of
        the number of modes, whilst "off" enables only single-threaded
        execution.

    mode_selection_kwargs : keyword arguments
        See :func:`.make_modes`.

    Returns
    -------
    kmat : :class:`.KnmMatrix`
        The resulting scattering matrix as a :class:`.KnmMatrix` object.

    Examples
    --------
    See :ref:`arbitrary_scatter_matrices`.
    """
    from finesse.utilities.homs import make_modes

    cdef:
        KnmWorkspace kws_x
        KnmWorkspace kws_y

    modes = make_modes(**mode_selection_kwargs)
    cdef int[:, ::1] modes_view = modes
    cdef int maxtem = np.max(modes[:, 0] + modes[:, 1])

    cdef KnmMatrix kmat = KnmMatrix(modes_view)

    knm_ws_init(&kws_x, qx1, qx2, xgamma, 1.0, nr, wavelength, maxtem)
    knm_ws_init(&kws_y, qy1, qy2, ygamma, 1.0, nr, wavelength, maxtem)

    cdef int parallel_opt
    if parallel == "on":
        parallel_opt = 1
    elif parallel == "off":
        parallel_opt = -1
    else:
        parallel_opt = 0

    compute_knm_matrix_bh(&kws_x, &kws_y, modes_view, kmat.data_view, parallel_opt)

    knm_ws_free(&kws_x)
    knm_ws_free(&kws_y)

    return kmat


# TODO (sjr) Create functions corresponding to different scattering
#            matrix types as they are implemented in the code (i.e.
#            things like aperture and map knm matrix computations)
def make_scatter_matrix(mtype, *args, **kwargs):
    """Constructs and computes a coupling coefficient scattering
    matrix of the specified type (via `mtype`).

    Parameters
    ----------
    mtype : str
        Type of scattering matrix to compute.

        The valid options are:

          - "bayerhelms" --- computes a Bayer-Helms scattering matrix,
                             see :func:`.make_bayerhelms_matrix`.

    *args : positional arguments
        The positional arguments to pass to the relevant scatter matrix function.

    **kwargs : keyword arguments
        The keyword arguments to pass to the relevant scatter matrix function.

    Returns
    -------
    kmat : :class:`.KnmMatrix`
        The resulting scattering matrix as a :class:`.KnmMatrix` object.

    Examples
    --------
    See :ref:`arbitrary_scatter_matrices`.
    """
    mtype_to_func = {"bayerhelms": make_bayerhelms_matrix}

    func = mtype_to_func.get(mtype.casefold())
    if func is None:
        raise ValueError(
            f"Unrecognised / not-yet-implemented mtype argument: {mtype}"
        )

    return func(*args, **kwargs)
