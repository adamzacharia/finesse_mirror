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

cimport numpy as np
import numpy as np

from finesse.cmath.cmath cimport carg, conj, creal, cimag, csqrt # complex.h functions
from finesse.cmath.cmath cimport exp, sqrt # math.h functions
from finesse.cmath cimport complex_t # type: np.complex128_t (i.e. double complex)
from finesse.cmath cimport Math # namespace of common mathematical routines
from finesse.cmath cimport ComplexMath # namespace of complex mathematical routines
from finesse.cmath cimport Gaussian # namespace of Gaussian beam routines
from finesse.cmath cimport HOM

cdef extern from "constants.h":
    double complex COMPLEX_0 # 0 + 0i
    double complex COMPLEX_1 # 1 + 0i
    double complex COMPLEX_I # 0 + 1i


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
    """
    cdef:
        readonly np.ndarray data
        complex_t[:, ::1] data_view
        complex_t* ptr
        int stride1
        int stride2
        readonly np.ndarray modes
        int[:, ::1] modes_view

        object model
        object comp
        unicode kdir

    def __init__(
        self,
        np.ndarray[complex_t, ndim=2, mode='c'] matrix,
        object model,
        object component,
        unicode kdir="",
    ):
        """Constructs a KnmMatrix from a pre-existing array.

        Parameters
        ----------
        matrix : :class:`numpy.ndarray`
            A 2D array of complex values corresponding to the underlying
            buffer of scattering matrix data. Must be "C" ordered, row-major.

        model : :class:`finesse.model.Model`
            The model associated with the matrix.

        component : :class:`finesse.components.general.Connector`
            The component that the scattering matrix belongs to.

        kdir : str
            A string representing the coupling direction of the matrix, e.g.
            "11" for a reflection at the first surface of an optic.
        """
        self.data = matrix
        self.model = model # TODO ddb - model does not need to be stored in the knm
        self.comp = component
        self.modes = model.homs
        self.kdir = kdir

        self.data_view = self.data
        self.modes_view = self.modes
        self.ptr = <complex_t*>&self.data_view[0,0]
        self.stride1 = matrix[:].strides[0]
        self.stride2 = matrix[:].strides[1]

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

    def  field_indices_from(self, key):
        N = self.modes_view.shape[0]
        key_size = len(key)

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



cdef complex_t rev_gouy(
    complex_t k,
    int n1, int m1, int n2, int m2,
    complex_t qx1, complex_t qy1,
    complex_t qx2, complex_t qy2
) nogil:
    cdef:
        double gouy_qx1 = Gaussian.gouy(qx1)
        double gouy_qy1 = Gaussian.gouy(qy1)
        double gouy_qx2 = Gaussian.gouy(qx2)
        double gouy_qy2 = Gaussian.gouy(qy2)
        double phase, phase1, phase2

    phase1 = (n1 + 0.5) * gouy_qx1 + (m1 + 0.5) * gouy_qy1
    phase2 = (n2 + 0.5) * gouy_qx2 + (m2 + 0.5) * gouy_qy2
    phase = phase2 - phase1

    return ComplexMath.rotate(k, phase)


cdef complex_t S_g(complex_t X, complex_t XS, complex_t F, complex_t FS, int m1, int m2) nogil:
    cdef:
        int s1, s2
        complex_t z, z1, z2
        complex_t nom1, nom2
        double denom1, denom2
        int i, j, k # loop indices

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
                ComplexMath.pow(XS, m1 - 2 * i) *
                ComplexMath.pow(X, m2 - 2 * j)
            )
            denom1 = (
                Math.factorial(m1 - 2 * i) *
                Math.factorial(m2 - 2 * j)
            )
            z1 = nom1 * Math.msign(i) / denom1
            z2 = COMPLEX_0
            for k in range(1 + Math.nmin(i , j)):
                nom2 = (
                    ComplexMath.pow(FS, i - k) *
                    ComplexMath.pow(F, j - k)
                )
                denom2 = (
                    Math.factorial(2 * k) *
                    Math.factorial(i - k) *
                    Math.factorial(j - k)
                )
                z2 += nom2 * Math.msign(k) / denom2
            z += z1 * z2

    return z


cdef complex_t S_u(complex_t X, complex_t XS, complex_t F, complex_t FS, int m1, int m2) nogil:
    cdef:
        int s3, s4
        complex_t z, z1, z2
        complex_t nom1, nom2
        double denom1, denom2
        int i, j, k # loop indices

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
                ComplexMath.pow(XS, m1 - 2 * i - 1) *
                ComplexMath.pow(X, m2 - 2 * j - 1)
            )
            denom1 = Math.factorial(m1 - 2 * i - 1) * Math.factorial(m2 - 2 * j - 1)
            z1 = nom1 * Math.msign(i) / denom1
            z2 = COMPLEX_0
            for k in range(1 + Math.nmin(i, j)):
                nom2 = (
                    ComplexMath.pow(FS, i - k) *
                    ComplexMath.pow(F, j - k)
                )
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
    complex_t q1, complex_t q2,
    double gamma,
    double nr, double lambda0
) nogil:
    cdef:
        double Theta, K0
        double gg0, z2z0
        double zr
        double out1
        complex_t K
        complex_t XS, X, FS, F
        complex_t ex
        complex_t k1, x1, x2
        complex_t out2
        complex_t sg, su

    if ComplexMath.eq(q1, q2):
        K = COMPLEX_0
        K0 = 0.0
        k1 = COMPLEX_1
        FS = COMPLEX_0
        F = COMPLEX_0
    else:
        zr = 1.0 / cimag(q2)
        K = (
            0.5 * (cimag(q1) - cimag(q2)) * zr +
            0.5 * (creal(q1) - creal(q2)) * zr * 1.0j
        )
        K0 = 2.0 * creal(K)
        # NOTE not possible for conj(K) to be -1 * COMPLEX_1,
        #      so we're fine to use unsafe version of inverse here
        k1 = ComplexMath.inverse_unsafe(csqrt(COMPLEX_1 + conj(K)))
        FS = 0.5 * K / (1.0 + K0)
        F = 0.5 * conj(K)

    Theta = Gaussian.w0_size(q2, nr, lambda0) / Gaussian.z_R(q2)

    if gamma == 0.0:
        x1 = x2 = XS = X = ex = COMPLEX_0
        gg0 = 0.0
    else:
        # gamma/gamma^hat_0
        gg0 = gamma / Theta
        # z^hat_2 / z^hat_0
        z2z0 = Gaussian.z_q(q2) / Gaussian.z_R(q2)

        # inner bracket of X^hat
        x1 = (z2z0 + 0.0j) - COMPLEX_I
        # inner bracket of X
        x2 = (z2z0 + 0.0j) + (COMPLEX_1 + 2.0 * conj(K))*COMPLEX_I

        # multiply by k1 which is (1 + K*)^(-0.5)
        # also multiply inner brackets calculated above by gamma/gamma^hat_0 factor
        XS = gg0 * x1 * k1 # X^hat
        X = gg0 * x2 * k1 # X
        ex = 0.5 * XS * X

    out1 = Math.msign(m2)
    out2 = (
        ComplexMath.pow(COMPLEX_1 + conj(K), 0.5 * (-m1 - m2 -1)) *
        sqrt(Math.factorial(m1) * Math.factorial(m2) * (1 + K0)**(m1 + 0.5))
    )

    sg = S_g(X, XS, F, FS, m1, m2)
    su = S_u(X, XS, F, FS, m1, m2)

    return out1 * exp(-creal(ex)) * ComplexMath.rotate(out2 * (sg - su), -cimag(ex))


cdef complex_t k_nmnm(
    int n1, int m1,
    int n2, int m2,
    complex_t qx1, complex_t qy1,
    complex_t qx2, complex_t qy2,
    double xgamma, double ygamma,
    double nr, double lambda0
) nogil:
    cdef:
        complex_t z1, z2

    if xgamma == 0 and ygamma == 0:
        if ComplexMath.eq(qx1, qx2) and ComplexMath.eq(qy1, qy2):
            if n1 == n2 and m1 == m2:
                return COMPLEX_1
            else:
                return COMPLEX_0

    # FIXME (sjr) The minus signs here need to be addressed / rationalised when
    #             we come to doing tests on the handedness of the co-ordinate system
    z1 = k_mm(n1, n2, qx1, qx2, xgamma, nr, lambda0)
    z2 = k_mm(m1, m2, qy1, qy2, -ygamma, nr, lambda0)

    return z1 * z2


cdef void _bayer_helms_outer_loop(
    complex_t[:, ::1] out,
    complex_t qx1, complex_t qy1,
    complex_t qx2, complex_t qy2,
    double xgamma, double ygamma,
    double nr_out,
    const int[:, ::1] homs,
    double lambda0,
    bint reverse_gouy,
    Py_ssize_t outer_index,
    Py_ssize_t N
) nogil:
    cdef:
        Py_ssize_t n1, n2, m1, m2
        Py_ssize_t i = outer_index
        Py_ssize_t j
        complex_t knm_single

    n1 = homs[i][0]
    m1 = homs[i][1]
    for j in range(N):
        n2 = homs[j][0]
        m2 = homs[j][1]
        knm_single = k_nmnm(
            n1, m1, n2, m2,
            qx1, qy1, qx2, qy2,
            xgamma, ygamma,
            nr_out,
            lambda0
        )
        if reverse_gouy:
            knm_single = rev_gouy(
                knm_single,
                n1, m1, n2, m2,
                qx1, qy1, qx2, qy2
            )

        out[j][i] = knm_single
        #out[j][i] = (1+i) + (1+j)*1j # debug: real is FROM HOM index, imag TO HOM index


def compute_knm_matrix_bh(
    complex_t qx1, complex_t qy1,
    complex_t qx2, complex_t qy2,
    double xgamma, double ygamma,
    double nr_out,
    const int[:, ::1] homs not None,
    double lambda0,
    bint reverse_gouy,
    complex_t[:, ::1] out=None
):
    r"""
    Compute the :math:`k_{nmn'm'}` matrix using the Bayer-Helms :cite:`BayerHelms` analytic method.

    For mathematical details on the exact equations used to compute the coupling coefficients
    see :ref:`hom_couplings`.

    Parameters
    ----------
    qx1 : complex
        Input beam parameter in tangential plane.

    qy1 : complex
        Input beam parameter in sagittal plane.

    qx2 : complex
        Output beam parameter in tangential plane.

    qy2 : complex
        Output beam parameter in sagittal plane.

    xgamma : float
        Misalignment angle from optical axis in tangential plane.

    ygamma : float
        Misalignment angle from optical axis in sagittal plane.

    nr_out : float
        Index of refraction of output section.

    homs : contiguous array
        Array of HG modes to compute couplings between, formatted as
        `[(n0, m0), (n1, m1), ...]`.

    lambda0 : float
        Default wavelength of the light field, in metres.

    reverse_gouy : bool
        If true sets the coupling coefficients, for each mode coupling,
        using the reverse gouy phase.

    out : contiguous array, optional
        Matrix in which the coupling coefficients are stored. If not specified
        then a new :class:`numpy.ndarray` object is returned.

    Returns
    -------
    knm_matrix : :class:`numpy.ndarray`
        The matrix of coupling coefficient values as a numpy array. If `out`
        is specified then this array object is returned.
    """
    cdef:
        Py_ssize_t N = homs.shape[0]
        Py_ssize_t i
        np.ndarray[complex_t, ndim=2] matrix

    if out is None:
        matrix = np.zeros((N, N), dtype=np.complex128)
        out = matrix

    # NOTE: only do parallel for-loop if nfields > 50 for now
    #       --> in terms of maxtem this means maxtem 9 (N=55)
    #           is the minimum required for multi-threading here
    if N > 50:
        for i in prange(N, nogil=True):
            _bayer_helms_outer_loop(out, qx1, qy1, qx2, qy2,
                             xgamma, ygamma, nr_out,
                             homs, lambda0, reverse_gouy,
                             i, N)
    else:
        for i in range(N):
            _bayer_helms_outer_loop(out, qx1, qy1, qx2, qy2,
                             xgamma, ygamma, nr_out,
                             homs, lambda0, reverse_gouy,
                             i, N)

    return out.base


def zero_tem00_phase(
    const complex_t[:, ::1] knm_mat not None,
    complex_t[:, ::1] out=None
):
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

        np.ndarray[complex_t, ndim=2] matrix

    if out is None:
        matrix = np.zeros((N, N), dtype=np.complex128)
        out = matrix

    for i in range(N):
        for j in range(N):
            out[i][j] = ComplexMath.rotate(knm_mat[i][j], -phase_k0000)

    return out.base


def flip_odd_horizontal(
    const complex_t[:, ::1] knm_mat not None,
    const int[:, ::1] homs not None,
    complex_t[:, ::1] out=None
):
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

        np.ndarray[complex_t, ndim=2] matrix

    if out is None:
        matrix = np.zeros((N, N), dtype=np.complex128)
        out = matrix

    for i in range(N):
        for j in range(N):
            n2 = homs[j][0]

            if Math.msign(n2) == -1:
                out[j][i] = -knm_mat[j][i]

    return out.base


def rev_all_gouy(
    const complex_t[:, ::1] knm_mat not None,
    const int[:, ::1] homs not None,
    complex_t qx1, complex_t qy1,
    complex_t qx2, complex_t qy2,
    complex_t[:, ::1] out=None
):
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

        np.ndarray[complex_t, ndim=2] matrix

    if out is None:
        matrix = np.zeros((N, N), dtype=np.complex128)
        out = matrix

    for i in range(N):
        n1 = homs[i][0]
        m1 = homs[i][1]
        for j in range(N):
            n2 = homs[j][0]
            m2 = homs[j][1]

            out[j][i] = rev_gouy(
                knm_mat[j][i],
                n1, m1, n2, m2,
                qx1, qy1, qx2, qy2
            )

    return out.base


def knm_loss(
    const complex_t[:, ::1] knm_mat not None,
    double[::1] out=None
):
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

        np.ndarray[double, ndim=1] losses

    if out is None:
        losses = np.ones(N)
        out = losses

    for i in range(N):
        for j in range(N):
            # TODO (sjr) this might need to be knm_mat[j][i] -- check
            out[i] -= ComplexMath.norm(knm_mat[i][j])

    return out.base
