"""Functions for common mathematical routines."""

import numpy as np

def apply_ABCD(Mabcd, q1, nr1, nr2):
    r"""Applies an ABCD matrix to the beam parameter `q1`.

    Uses a source medium index of refraction `nr1` and
    a target medium index of refraction `nr2` when computing
    the new beam parameter.

    The value of the new beam parameter returned is given by,

    .. math::
        q = n_{r,2} \frac{A \frac{q_1}{n_{r,1}} + B}{ C \frac{q1}{n_{r_1}} + D},

    where :math:`A`, :math:`B`, :math:`C`, :math:`D` are the
    corresponding elements of the ABCD matrix `Mabcd`.

    Parameters
    ----------
    Mabcd : :class:`numpy.matrix`
        The ABCD matrix with which to transform `q1`.

    q1 : :class:`.BeamParam`
        The input beam parameter (or tuple of).

    nr1 : float
        Index of refraction of source medium.

    nr2 : float
        Index of refraction of target medium.

    Returns
    -------
    out : :class:`.BeamParam`
        A new beam parameter object equal to the transformation
        of `q1` with `Mabcd`.
    """
    from finesse import BeamParam
    if hasattr(q1, '__getitem__'):
        q1x = complex(q1[0])
        q1y = complex(q1[1])

        bpx = BeamParam(
            nr=nr2,
            q=nr2 * (Mabcd[0, 0] * q1x/float(nr1) + Mabcd[0, 1])\
              / (Mabcd[1, 0] * q1x/float(nr1) + Mabcd[1, 1])
        )
        bpy = BeamParam(
            nr=nr2,
            q=nr2 * (Mabcd[0, 0] * q1y/float(nr1) + Mabcd[0, 1])\
              / (Mabcd[1, 0] * q1y/float(nr1) + Mabcd[1, 1])
        )
        return bpx, bpy

    q1 = complex(q1)
    return BeamParam(
        nr=nr2,
        q=nr2 * (Mabcd[0, 0] * q1/float(nr1) + Mabcd[0, 1]) / (Mabcd[1, 0] * q1/float(nr1) + Mabcd[1, 1])
    )

def z_rotate_phase(z, ph):
    """Rotation of the phase of a complex number by an amount in radians.

    Parameters
    ----------
    z : complex
        A complex number, this parameter is not modified in this method.

    ph : float
        The amount, in radians, to rotate the phase of `z` by.

    Returns
    -------
    zrot : complex
        A new complex number defined as the rotation of the phase of `z`
        by `ph` radians.
    """
    cph = np.cos(ph)
    sph = np.sin(ph)
    return complex(z.real * cph - z.imag * sph, z.real * sph + z.imag * cph)

def z_multiply_real_phase(z, a, ph):
    """Multiplication of complex number by real number and phase in radians.

    Parameters
    ----------
    z : complex
        A complex number, this parameter is not modified in this method.

    a : float
        Scaling factor to apply to the result.

    ph : float
        The phase, in radians.

    Returns
    -------
    zrot : complex
        A new complex number defined as the multiplication of `z` by
        the phase `ph` and scaling factor `a`.
    """
    cph = np.cos(ph)
    sph = np.sin(ph)
    return complex(a * (z.real * cph - z.imag * sph), a * (z.real * sph + z.imag * cph))

def u_single(n, q, x, nr):
    """Compute single plane of normalised HG function.

    Parameters
    ----------
    n : int
        Mode index.

    q : :class:`.BeamParam`
        Beam parameter.

    x : float
        Spatial data point.

    nr : float
        Index of refraction.

    Returns
    -------
    out : complex
        Data point of HG function for a single plane.
    """
    k = 2*np.pi / (q.wavelength * nr)

    herm_coeffs = np.zeros(1+n)
    herm_coeffs[-1] = 1
    factor = ((2/np.pi)**0.25 / np.sqrt(2**n * np.math.factorial(n) * q.w0)
                * np.polynomial.hermite.hermval(np.sqrt(2) * x / q.w, herm_coeffs))

    q0 = complex(0.0, q.zr)
    z1 = np.sqrt(q0/q.q)
    z2 = np.sqrt((q0 * q.conjugate().q) / (q0.conjugate() * q.q))
    z3 = z1 * z2**n

    abs_q = np.abs(q.q)
    inv_q = complex(q.real / abs_q, q.imag/ abs_q)
    phase = -1.0 * inv_q * k * x * x / 2.0

    factor *= np.exp(-1.0 * phase.imag)
    z4 = z_multiply_real_phase(z3, factor, phase.real)

    return z4

# TODO: add exact form of equations computed along with reference to Siegman's Lasers to docstrings
def unm(n, m, qx, qy, x, y, nr):
    """Compute normalised Hermite-Gauss function.

    Parameters
    ----------
    n : int
        Mode index for tangential plane.

    m : int
        Mode index for sagittal plane.

    qx : :class:`.BeamParam`
        Beam parameter for tangential plane.

    qy : :class:`.BeamParam`
        Beam parameter for sagittal plane.

    x : float
        Position on x-axis.

    y : float
        Position on y-axis.

    nr : float
        Index of refraction.
    """
    zx = u_single(n, qx, x, nr)
    zy = u_single(m, qy, y, nr)

    return zx * zy
