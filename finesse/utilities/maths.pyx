"""Common mathematical routines used by several sub-modules of the Finesse package.

.. note::
    **For developers:**

    The functions in this extension are to be used by the Python sub-modules of
    Finesse. When writing additional Cython extensions, use the functions found
    in `finesse.cmath` instead for the best performance.

    This is the principle behind the separation of ``finesse.utilities.maths`` and
    ``finesse.cmath``. The latter only exposes `cdef` functions and therefore cannot
    be used from within the pure Python parts of Finesse.

    See :ref:`cython_guide` for further details.
"""

# FIXME (sjr) This file might be surplus to requirements, could just make everything in
#             finesse.cymath cpdef?

cimport cython
cimport numpy as np
import numpy as np

from finesse.cymath cimport complex_t
from finesse.cymath.complex cimport crotate, ceq
from finesse.cymath.gaussbeam cimport beam_size, gouy
from finesse.cymath.gaussbeam cimport transform_q as trns_q


def transform_q(double[:, ::1] Mabcd, complex_t q1, double nr1=1.0, double nr2=1.0):
    r"""
    transform_q(Mabcd, q1, nr1, nr2)

    Applies the ABCD matrix `Mabcd` to the beam parameter `q1`.

    Uses a source medium index of refraction `nr1` and
    a target medium index of refraction `nr2` when computing
    the new beam parameter.

    The value of the new beam parameter returned is given by,

    .. math::
        q_2 = n_{r,2} \frac{A \frac{q_1}{n_{r,1}} + B}{ C \frac{q_1}{n_{r_1}} + D},

    where :math:`A`, :math:`B`, :math:`C`, :math:`D` are the
    corresponding elements of the ABCD matrix `Mabcd`.

    Parameters
    ----------
    Mabcd : :class:`numpy.ndarray`
        The ABCD matrix with which to transform `q1`.

    q1 : np.complex128
        The input beam parameter.

    nr1 : float
        Index of refraction of source medium.

    nr2 : float
        Index of refraction of target medium.

    Returns
    -------
    out : np.complex128
        A new beam parameter equal to the transformation
        of `q1` with `Mabcd`.
    """
    return trns_q(Mabcd, q1, nr1, nr2)


@cython.boundscheck(False)
@cython.wraparound(False)
@cython.initializedcheck(False)
cpdef void abcd_multiply(
    const double[:, ::1] m1,
    const double[:, ::1] m2,
    double[:, ::1] out,
):
    """Multiply two ABCD matrices.

    This function only works for the multiplication of two
    2x2 matrices. Due to this, it is much more efficient to
    use than a more generic matrix multiplication algorithm.

    Parameters
    ----------
    m1, m2 : array-like
        2x2 ABCD matrices.

    out : array-like
        The result of m1 * m2.
    """
    cdef:
        double A1 = m1[0][0]
        double B1 = m1[0][1]
        double C1 = m1[1][0]
        double D1 = m1[1][1]

        double A2 = m2[0][0]
        double B2 = m2[0][1]
        double C2 = m2[1][0]
        double D2 = m2[1][1]

    out[0][0] = A1 * A2 + B1 * C2
    out[0][1] = A1 * B2 + B1 * D2
    out[1][0] = C1 * A2 + D1 * C2
    out[1][1] = C1 * B2 + D1 * D2


@cython.boundscheck(False)
@cython.wraparound(False)
@cython.initializedcheck(False)
def multiply_abcd_sequence(const double[:, :, ::1] ms not None):
    """Multiply a sequence of ABCD matrices together.

    This function will only operate on an array of 2x2 matrices. Due
    to this, it is much more efficient to use than more generic
    methods such as numpy.linalg.multi_dot.

    Parameters
    ----------
    ms : array-like
        A (N, 2, 2) array of ABCD matrices.

    Returns
    -------
    out : :class:`numpy.ndarray`
        A 2x2 ABCD matrix of the final result of the multiplications.
    """
    cdef:
        Py_ssize_t N = ms.shape[0]
        Py_ssize_t i
        np.ndarray[double, ndim=2] M = np.eye(2)
        double[:, ::1] M_view = M

    for i in range(N):
        abcd_multiply(M_view, ms[i], M_view)

    return M

def beam_radius(complex_t q, double nr, double lambda0):
    return beam_size(q, nr, lambda0)


def gouy_phase(complex_t q):
    return gouy(q)


def zrotate(complex_t z, double ph):
    """
    zrotate(z, ph)

    Rotation of the phase of a complex number by an amount in radians.

    Parameters
    ----------
    z : np.complex128
        A complex number, this parameter is not modified in this method.

    ph : float
        The amount, in radians, to rotate the phase of `z` by.

    Returns
    -------
    out : np.complex128
        A new complex number defined as the rotation of the phase of `z`
        by `ph` radians.
    """
    cdef complex_t z2 = crotate(z, ph)
    return z2


def complex_equal(complex_t z1, complex_t z2):
    """
    complex_equal(z1, z2)

    Determines whether the two complex numbers, `z1` and `z2`, are equal.

    Parameters
    ----------
    z1 : np.complex128
        A complex number.

    z2 : np.complex128
        A complex number.

    Returns
    -------
    out : bool
        True if z1 == z2 (to within `1e-13`), otherwise False.
    """
    return ceq(z1, z2)
