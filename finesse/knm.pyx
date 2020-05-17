#cython: boundscheck=False, wraparound=False, initializedcheck=False

## no bounds-checking performed on arrays / memoryviews
## no negative indexing of arrays
## no checks for memoryview initialisation on every access operation

"""
Functions for the computation of coupling coefficients. See :ref:`hom_couplings` for details
on how the coupling coefficients are computed in this sub-module.
"""

import cython
from cython.parallel import prange
from libc.string cimport memset

cimport numpy as np
import numpy as np

from finesse.cmath.cmath cimport carg, conj, creal, cimag, csqrt # complex.h functions
from finesse.cmath.cmath cimport exp, sqrt, cos, sin # math.h functions
from finesse.cmath cimport complex_t # type: np.complex128_t (i.e. double complex)
from finesse.cmath cimport Math # namespace of common mathematical routines
from finesse.cmath cimport ComplexMath # namespace of complex mathematical routines
from finesse.cmath cimport Gaussian # namespace of Gaussian beam routines
from finesse.cmath cimport HOM


cdef class KnmMatrix:
    """
    Higher-Order-Mode (HOM) scattering matrix container. Essentially a wrapper
    around a 2D NumPy array with methods for conveniently accessing specific
    couplings and plotting the matrix as a colormesh.

    All component coupling coefficient matrices are stored as objects of this
    type - e.g. the scattering matrix on reflection from the first surface of some
    mirror ``M`` that is part of a model ``ifo`` can be accessed with ``ifo.M.K11``.
    The `data` attribute of this object then allows direct access to the underlying
    NumPy array, whilst the `modes` attribute gives access to a copy of the mode
    indices used to produce this scattering matrix (i.e. the
    :attr:`finesse.model.Model.homs` array of the associated model).

    Parameters
    ----------
    matrix : :class:`numpy.ndarray`
        A 2D array of complex values corresponding to the underlying
        buffer of scattering matrix data.

    model : :class:`finesse.model.Model`
        The model associated with the matrix.

    component : :class:`finesse.components.general.Connector`
        The component that the scattering matrix belongs to.

    kdir : str
        A string representing the coupling direction of the matrix, e.g.
        "11" for a reflection at the first surface of an optic.
    """

    def __init__(
        self,
        np.ndarray[complex_t, ndim=2, mode='c'] matrix,
        object model,
        object component,
        unicode kdir="",
    ):
        self.data = matrix
        self.comp = component
        self.modes = model.homs
        self.kdir = kdir

        self.data_view = self.data
        self.modes_view = self.modes
        self.ptr = <complex_t*>&self.data_view[0,0]
        self.stride1 = matrix[:].strides[0]//sizeof(complex_t)
        self.stride2 = matrix[:].strides[1]//sizeof(complex_t)

    def __str__(self):
        cdef:
            Py_ssize_t i, j
            int n1, m1, n2, m2
            Py_ssize_t N = self.modes_view.shape[0]

        s = ""
        comp_name = self.comp.name

        for i in range(N):
            n1 = self.modes_view[i][0]
            m1 = self.modes_view[i][1]
            for j in range(N):
                n2 = self.modes_view[j][0]
                m2 = self.modes_view[j][1]

                s += (f"{comp_name}.K{self.kdir}[{i}][{j}]: coupling {n1} {m1} "
                      f"-> {n2} {m2} = {self.data_view[i][j]}\n")

        return s

    cdef (Py_ssize_t, Py_ssize_t) field_indices_from(self, key):
        cdef:
            Py_ssize_t i, j
            int n1, m1, n2, m2
            Py_ssize_t N = self.modes_view.shape[0]
            Py_ssize_t key_size = len(key)

        if key_size == 2: # getting [i, j] element directly
            i, j = key
        elif key_size == 4: # getting nm -> n'm' coupling
            n1, m1, n2, m2 = key

            i = HOM.field_index(n1, m1, self.modes_view)
            j = HOM.field_index(n2, m2, self.modes_view)
        else:
            i = j = N

        return i, j

    def __getitem__(self, key):
        cdef:
            Py_ssize_t i, j
            Py_ssize_t N = self.modes_view.shape[0]

        i, j = self.field_indices_from(key)

        if i >= N or j >= N:
            msg = """Key must be an integer sequence of:

    - length 2 -- i.e. an i, j pair corresponding to the field indices; where both i and j
      must be less than the number of modes present.
    - or length 4 -- i.e. a n1, m1, n2, m2 coupling; where each mode index must be present
      in the mode indices of the model.
            """
            raise ValueError(msg)

        return self.data_view[j][i]

    def get(self, key, default=None):
        """Retrieves the coupling coefficient corresponding to the `key`, returning
        `default` if this `key` is invalid.

        Parameters
        ----------
        key : integer sequence
            An integer sequence of:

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
            Py_ssize_t i = HOM.field_index(n1, m1, self.modes_view)
            Py_ssize_t j = HOM.field_index(n2, m2, self.modes_view)

        return self.data_view[j][i]

    @property
    def component(self):
        """The component that the scattering matrix belongs to."""
        return self.comp

    def plot(self, mode="amplitude", cmap=None, show=True, filename=None):
        """Plots the coupling coefficient matrix.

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

        cax = ax.pcolormesh(func(knm), cmap=cmap)
        add_colorbar(cax, label=label)

        numrows, numcols = knm.shape

        hom_ticks = [f"[{n},{m}]" for n, m in self.modes]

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
                    f"x={hom_ticks[col]}, y={hom_ticks[row]}, z={z:.4g}"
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


cdef void knm_ws_init(
    KnmWorkspace* kws,
    complex_t q1,
    complex_t q2,
    double beta,
    double beta_factor,
    double nr,
    double lambda0,
    bint is_mismatch_changing=True,
    bint is_alignment_changing=False
) nogil:
    kws.nr = nr
    kws.lambda0 = lambda0
    kws.beta_factor = beta_factor
    kws.is_mm_changing = is_mismatch_changing
    kws.is_alignment_changing = is_alignment_changing
    kws.total_reflection = False

    knm_ws_reset_mm_cpow_caches(kws)
    knm_ws_reset_alignment_cpow_caches(kws)
    knm_ws_recompute(kws, q1, q2, beta)

cdef inline void knm_ws_init_totalrefl(KnmWorkspace* kws) nogil:
    kws.total_reflection = True

cdef void knm_ws_reset_mm_cpow_caches(KnmWorkspace* kws) nogil:
    memset(kws.F_pow_cache, 0, 101 * sizeof(complex_t))
    memset(kws.FS_pow_cache, 0, 101 * sizeof(complex_t))
    kws.F_pow_cache[0] = COMPLEX_1
    kws.FS_pow_cache[0] = COMPLEX_1
    kws.F_pow_cache_n = 0
    kws.FS_pow_cache_n = 0

cdef void knm_ws_reset_alignment_cpow_caches(KnmWorkspace* kws) nogil:
    memset(kws.X_pow_cache, 0, 101 * sizeof(complex_t))
    memset(kws.XS_pow_cache, 0, 101 * sizeof(complex_t))
    kws.X_pow_cache[0] = COMPLEX_1
    kws.XS_pow_cache[0] = COMPLEX_1
    kws.X_pow_cache_n = 0
    kws.XS_pow_cache_n = 0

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

    kws.gouy1 = Gaussian.gouy(q1)
    kws.gouy2 = Gaussian.gouy(q2)

    knm_ws_reset_mm_cpow_caches(kws)

    kws.matched = ComplexMath.eq(q1, q2)
    if kws.matched:
        kws.K_conj = COMPLEX_0
        kws.k1 = COMPLEX_1
        kws.K0 = 0.0
        kws.FS = COMPLEX_0
        kws.F = COMPLEX_0
        # F and FS are zero so set cache indices to maximum immediately
        # so that pow_cached gives 0 for any n > 0
        kws.F_pow_cache_n = 100
        kws.FS_pow_cache_n = 100
    else:
        zr = 1.0 / cimag(q2)

        K = 0.5 * zr * ((cimag(q1) - cimag(q2)) + (creal(q1) - creal(q2)) * 1.0j)
        kws.K_conj = conj(K)
        kws.k1 = ComplexMath.inverse_unsafe(csqrt(COMPLEX_1 + kws.K_conj))
        kws.K0 = 2.0 * creal(K)

        kws.F = 0.5 * kws.K_conj
        kws.FS = 0.5 * K / (1.0 + kws.K0)

cdef void knm_ws_recompute_misalignment(KnmWorkspace* kws, double beta) nogil:
    cdef:
        double Theta, gg0, z2z0
        complex_t x1, x2

    knm_ws_reset_alignment_cpow_caches(kws)

    kws.gamma = kws.beta_factor * beta
    kws.aligned = kws.gamma == 0.0
    if kws.aligned:
        kws.X = COMPLEX_0
        kws.XS = COMPLEX_0
        kws.ex = COMPLEX_0
        # X and XS are zero so set cache indices to maximum immediately
        # so that pow_cached gives 0 for any n > 0
        kws.X_pow_cache_n = 100
        kws.XS_pow_cache_n = 100

        # below not actually used when aligned but initialise anyway
        kws.ex_cos_phase = 1.0
        kws.ex_sin_phase = 0.0
    else:
        Theta = Gaussian.w0_size(kws.q2, kws.nr, kws.lambda0) / Gaussian.z_R(kws.q2)
        gg0 = kws.gamma / Theta
        z2z0 = Gaussian.z_q(kws.q2) / Gaussian.z_R(kws.q2)

        x1 = (z2z0 + 0.0j) - COMPLEX_I
        x2 = (z2z0 + 0.0j) + (COMPLEX_1 + 2.0 * kws.K_conj) * COMPLEX_I

        kws.X = gg0 * x2 * kws.k1
        kws.XS = gg0 * x1 * kws.k1
        kws.ex = 0.5 * kws.XS * kws.X

        # pre-compute the rotation phase for use in k_mm
        kws.ex_cos_phase = cos(cimag(kws.ex))
        kws.ex_sin_phase = -sin(cimag(kws.ex))


cdef complex_t rev_gouy(
    complex_t k,
    int n1, int m1, int n2, int m2,
    KnmWorkspace* kws_x, KnmWorkspace* kws_y,
) nogil:
    cdef:
        double phase1, phase2

    phase1 = (n1 + 0.5) * kws_x.gouy1 + (m1 + 0.5) * kws_y.gouy1
    phase2 = (n2 + 0.5) * kws_x.gouy2 + (m2 + 0.5) * kws_y.gouy2

    return ComplexMath.rotate(k, phase2 - phase1)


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
            nom1 = (
                ComplexMath.pow_cached(XS, m1 - 2 * i, kws.XS_pow_cache, &kws.XS_pow_cache_n) *
                ComplexMath.pow_cached(X, m2 - 2 * j, kws.X_pow_cache, &kws.X_pow_cache_n)
            )
            if nom1 == COMPLEX_0:
                continue

            denom1 = (
                Math.factorial(m1 - 2 * i) *
                Math.factorial(m2 - 2 * j)
            )
            z1 = nom1 * Math.msign(i) / denom1
            z2 = COMPLEX_0
            for k in range(1 + Math.nmin(i , j)):
                nom2 = (
                    ComplexMath.pow_cached(FS, i - k, kws.FS_pow_cache, &kws.FS_pow_cache_n) *
                    ComplexMath.pow_cached(F, j - k, kws.F_pow_cache, &kws.F_pow_cache_n)
                )
                if nom2 == COMPLEX_0:
                    continue

                denom2 = (
                    Math.factorial(2 * k) *
                    Math.factorial(i - k) *
                    Math.factorial(j - k)
                )
                z2 += nom2 * Math.msign(k) / denom2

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
            nom1 = (
                ComplexMath.pow_cached(XS, m1 - 2 * i - 1, kws.XS_pow_cache, &kws.XS_pow_cache_n) *
                ComplexMath.pow_cached(X, m2 - 2 * j - 1, kws.X_pow_cache, &kws.X_pow_cache_n)
            )
            if nom1 == COMPLEX_0:
                continue

            denom1 = Math.factorial(m1 - 2 * i - 1) * Math.factorial(m2 - 2 * j - 1)
            z1 = nom1 * Math.msign(i) / denom1
            z2 = COMPLEX_0
            for k in range(1 + Math.nmin(i, j)):
                nom2 = (
                    ComplexMath.pow_cached(FS, i - k, kws.FS_pow_cache, &kws.FS_pow_cache_n) *
                    ComplexMath.pow_cached(F, j - k, kws.F_pow_cache, &kws.F_pow_cache_n)
                )
                if nom2 == COMPLEX_0:
                    continue

                denom2 = (
                    Math.factorial(2 * k + 1) *
                    Math.factorial(i - k) *
                    Math.factorial(j - k)
                )
                z2 += nom2 * Math.msign(k) / denom2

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

    out1 = Math.msign(m2)
    if kws.matched:
        out2 = sqrt(Math.factorial(m1) * Math.factorial(m2))
    else:
        out2 = (
            ComplexMath.pow(COMPLEX_1 + kws.K_conj, 0.5 * (-m1 - m2 -1)) *
            sqrt(Math.factorial(m1) * Math.factorial(m2) * (1 + kws.K0)**(m1 + 0.5))
        )

    sg = S_g(kws, m1, m2)
    su = S_u(kws, m1, m2)

    if kws.aligned:
        return out1 * out2 * (sg - su)

    return out1 * exp(-creal(kws.ex)) * ComplexMath.rotate2(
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
                return COMPLEX_1
            else:
                return COMPLEX_0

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


cdef void compute_knm_matrix_bh(
    KnmWorkspace* kws_x, KnmWorkspace* kws_y,
    const int[:, ::1] homs,
    complex_t[:, ::1] out
):
    cdef:
        Py_ssize_t N = homs.shape[0]
        Py_ssize_t i

    # NOTE: only do parallel for-loop if nfields > 50 for now
    #       --> in terms of maxtem this means maxtem 9 (N=55)
    #           is the minimum required for multi-threading here
    if N > 50:
        for i in prange(N, nogil=True, schedule="static"):
            _bayer_helms_outer_loop(out, homs, kws_x, kws_y, i, N)
    else:
        for i in range(N):
            _bayer_helms_outer_loop(out, homs, kws_x, kws_y, i, N)


cdef void zero_tem00_phase(
    const complex_t[:, ::1] knm_mat,
    complex_t[:, ::1] out
) nogil:
    """
    Rotates all coupling coefficients in the matrix `knm_mat` by the phase of
    the :math:`k_{0000}` coupling coefficient.

    Parameters
    ----------
    knm_mat : contiguous array
        The matrix of coupling coefficients.

    out : contiguous array, optional
        Optional matrix in which store the computed results. If not specified
        then a new :class:`numpy.ndarray` is returned.

    Returns
    -------
    knm_matrix : :class:`numpy.ndarray`
        The matrix of coupling coefficient values, with phases modified, as a
        numpy array. If `out` is specified then this array object is returned.
    """
    cdef:
        Py_ssize_t i, j
        Py_ssize_t N = knm_mat.shape[0]
        double phase_k0000 = carg(knm_mat[0][0])

    for i in range(N):
        for j in range(N):
            out[i][j] = ComplexMath.rotate(knm_mat[i][j], -phase_k0000)


cdef void flip_odd_horizontal(
    const complex_t[:, ::1] knm_mat,
    const int[:, ::1] homs,
    complex_t[:, ::1] out
) nogil:
    """
    Flips the sign of all odd couplings in the sagittal plane.

    Parameters
    ----------
    knm_mat : contiguous array
        The matrix of coupling coefficients.

    homs : contiguous array
        Array of HG modes to compute couplings between, formatted as
        `[(n0, m0), (n1, m1), ...]`.

    out : contiguous array, optional
        Optional matrix in which store the computed results. If not specified
        then a new :class:`numpy.ndarray` is returned.

    Returns
    -------
    knm_matrix : :class:`numpy.ndarray`
        The matrix of coupling coefficient values, with flipped values, as a numpy
        array. If `out` is specified then this array object is returned.
    """
    cdef:
        Py_ssize_t i, j
        int n2
        Py_ssize_t N = knm_mat.shape[0]

    for i in range(N):
        for j in range(N):
            n2 = homs[j][0]

            if Math.msign(n2) == -1:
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

    Parameters
    ----------
    knm_mat : contiguous array
        The matrix of coupling coefficients.

    homs : contiguous array
        Array of HG modes that the couplings were computed between, formatted as
        `[(n0, m0), (n1, m1), ...]`.

    qx1 : np.complex128
        Input beam parameter in tangential plane.

    qy1 : np.complex128
        Input beam parameter in sagittal plane.

    qx2 : np.complex128
        Output beam parameter in tangential plane.

    qy2 : np.complex128
        Output beam parameter in sagittal plane.

    out : contiguous array, optional
        Optional matrix in which store the computed results. If not specified
        then a new :class:`numpy.ndarray` is returned.

    Returns
    -------
    knm_matrix : :class:`numpy.ndarray`
        The matrix of coupling coefficient values, with reversed Gouy phases, as a numpy
        array. If `out` is specified then this array object is returned.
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
    """
    Computes total losses from each mode (n, m) to all
    other mode couplings (including itself).

    .. note::
        If `out` is specified then this function expects it
        to be initialised with all ones - e.g. via `np.ones`.

    Parameters
    ----------
    knm_mat : contiguous array
        The matrix of coupling coefficients.

    out : contiguous array, optional
        Optional array in which store the computed results. If not specified
        then a new :class:`numpy.ndarray` is returned.

    Returns
    -------
    losses : :class:`numpy.ndarray`
        The array of losses from each mode to the other modes. If `out` is
        specified then this array object is returned.
    """
    cdef:
        Py_ssize_t i, j
        Py_ssize_t N = knm_mat.shape[0]

    for i in range(N):
        for j in range(N):
            # TODO (sjr) this might need to be knm_mat[j][i] -- check
            out[i] -= ComplexMath.norm(knm_mat[i][j])
