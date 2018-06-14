"""
Useful common utility functions used throughout the
Finesse package.
"""

import re
from itertools import tee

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
    iterable : Sub-class of :class:`.collections._collections_abc.Iterable`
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
