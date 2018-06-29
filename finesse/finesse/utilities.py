"""
Useful common utility functions used throughout the
Finesse package.
"""

from enum import Enum
import re
from itertools import tee

class SI(Enum):
    """Enum defining common SI unit constant names. Look-up
    the corresponding values with the `finesse.utilities.SI_MAP`
    dictionary.

    Examples
    --------
    To get the constant for `SI.MILLI` simply look-up:

    >>> SI_MAP[SI.MILLI]
    1e-3
    """
    YOCTO = 0
    ZEPTO = 1
    ATTO = 2
    FEMTO = 3
    PICO = 4
    NANO = 5
    MICRO = 6
    MILLI = 7
    CENTI = 8
    DECI = 9
    NONE = 10
    KILO = 11
    MEGA = 12
    GIGA = 13
    TERA = 14
    PETA = 15

SI_VALUE = {
    SI.YOCTO : 1E-24,
    SI.ZEPTO : 1E-21,
    SI.ATTO : 1E-18,
    SI.FEMTO : 1E-15,
    SI.PICO : 1E-12,
    SI.NANO : 1E-9,
    SI.MICRO : 1E-6,
    SI.MILLI : 1E-3,
    SI.CENTI : 1E-2,
    SI.DECI : 1E-1,
    SI.NONE : 1.0,
    SI.KILO : 1E3,
    SI.MEGA : 1E6,
    SI.GIGA : 1E9,
    SI.TERA : 1E12,
    SI.PETA : 1E15
}

SI_LABEL = {
    SI.YOCTO : 'y',
    SI.ZEPTO : 'z',
    SI.ATTO : 'a',
    SI.FEMTO : 'f',
    SI.PICO : 'p',
    SI.NANO : 'n',
    SI.MICRO : 'u',
    SI.MILLI : 'm',
    SI.CENTI : 'c',
    SI.DECI : 'd',
    SI.KILO : 'k',
    SI.MEGA : 'M',
    SI.GIGA : 'G',
    SI.TERA : 'T',
    SI.PETA : 'P'
}

def check_name(name):
    """Checks the validity of a component or node name.

    Parameters
    ----------
    name : str
        The name to check.

    Returns
    -------
    name : str
        The name passed to this function if valid.

    Raises
    ------
    Exception
        If `name` contains non-alphanumeric / underscore characters.
    """
    if not re.compile("^[a-zA-Z0-9_]*$").match(name):
        raise Exception("Name `{}` is not valid. Alphanumeric and underscores only".format(name))
    return name

def pairwise(iterable):
    """Iterates through each pair in a iterable.

    Parameters
    ----------
    iterable : Sub-class of :class:`collections.Iterable`
        An iterable object.

    Returns
    -------
    zip
        A zip object whose `.next()` method returns a tuple where the i-th
        element comes from the i-th iterable argument.
    """
    a, b = tee(iterable)
    next(b, None)
    return zip(a, b)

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
