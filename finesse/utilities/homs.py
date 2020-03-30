"""
Functions for manipulating Higher Order Modes.
"""

from __future__ import division

import logging
import numbers

import numpy as np


LOGGER = logging.getLogger(__name__)


def make_modes(select=None, maxtem=None, unique=True):
    """Construct a 2D :class:`numpy.ndarray` of HOM indices.

    Parameters
    ----------
    select : sequence, str, optional; default: None
        Identifier for the mode indices to generate. This can be:

        - An iterable of mode indices, where each element in the iterable
          must unpack to two integer convertible values.
        - A string identifying the type of modes to include, must be
          one of "even", "odd", "tangential" (or "x") or "sagittal" (or "y").

    maxtem : int, optional; default: None
        Optional maximum mode order, applicable only for when `select` is
        a string. This is ignored if `select` is not a string.

    unique : bool, optional; default: True
        Flag indicating whether to ensure the mode index array returned is
        an array of unique mode indices.

    Returns
    -------
    out : :class:`numpy.ndarray`
        An array of mode indices.

    Examples
    --------

    Modes up to a maximum order of 2:

    >>> make_modes(maxtem=2)
    >>> array([[0, 0], [0, 1], [0, 2], [1, 0], [1, 1], [2, 0]], dtype=int32)

    Even modes up to order 4:

    >>> make_modes("even", maxtem=4)
    >>> array([[0, 0], [0, 2], [0, 4], [2, 0], [2, 2], [4, 0]], dtype=int32)

    Sagittal modes up to order 3:

    >>> make_modes("y", maxtem=3)
    >>> array([[0, 0], [0, 1], [0, 2], [0, 3]], dtype=int32)

    Modes from a list of strings:

    >>> make_modes(["00", "11", "22"])
    >>> array([[0, 0], [1, 1], [2, 2]], dtype=int32)
    """
    # TODO (sjr) write error messages for each exception raised here
    if select is None and maxtem is None:
        raise ValueError()

    if select is None:
        _check_maxtem(maxtem)

        limit = 1 + int(maxtem)
        N = int(limit * (1 + limit) / 2)
        modes = np.zeros(N, dtype=(np.intc, 2))

        count = 0
        for n in range(limit):
            for m in range(limit):
                if n + m <= maxtem:
                    modes[count] = (n, m)
                    count += 1

    elif isinstance(select, str):
        switch = {
            "even": make_even_modes,
            "odd": make_odd_modes,
            "tangential": make_tangential_modes,
            "sagittal": make_sagittal_modes,
            "x": make_tangential_modes,
            "y": make_sagittal_modes,
        }

        if select.casefold() not in switch:
            raise ValueError()

        modes = switch[select.casefold()](maxtem)

    else:
        if maxtem is not None:
            LOGGER.warning(
                "Ignoring maxtem argument given to make_modes as "
                "an iterable has already been provided."
            )

        modes = np.zeros(len(select), dtype=(np.intc, 2))
        for i, mode in enumerate(select):
            if len(mode) != 2:
                raise ValueError()

            try:
                n, m = mode
                modes[i] = (int(n), int(m))
            except TypeError:
                raise TypeError()

    if unique:
        return np.unique(modes, axis=0)

    return modes


def make_even_modes(maxtem):
    all_modes = make_modes(maxtem=maxtem)

    return np.array([(n, m) for n, m in all_modes if not n % 2 and not m % 2])


def make_odd_modes(maxtem):
    all_modes = make_modes(maxtem=maxtem)

    return np.array(
        [(n, m) for n, m in all_modes if (n % 2 or not n) and (m % 2 or not m)]
    )


def make_tangential_modes(maxtem):
    _check_maxtem(maxtem)

    N = 1 + maxtem
    modes = np.zeros(N, dtype=(np.intc, 2))

    for n in range(N):
        modes[n] = (n, 0)

    return modes


def make_sagittal_modes(maxtem):
    _check_maxtem(maxtem)

    N = 1 + maxtem
    modes = np.zeros(N, dtype=(np.intc, 2))

    for m in range(N):
        modes[m] = (0, m)

    return modes


def insert_modes(modes, new_modes):
    """Inserts the mode indices in `new_modes` into the `modes` array
    at the correct (sorted) position(s).

    Parameters
    ----------
    modes : :class:`numpy.ndarray`
        An array of HOM indices.

    new_modes : sequence, str
        A single mode index pair or an iterable of mode indices. Each
        element must unpack to two integer convertible values.

    Returns
    -------
    out : :class:`numpy.ndarray`
        A sorted array of HOM indices consisting of the original contents
        of `modes` with the mode indices from `new_modes` included.
    """
    if not hasattr(new_modes, "__getitem__"):
        raise ValueError()
    if not hasattr(new_modes[0], "__getitem__") or isinstance(new_modes, str):
        new_modes = [new_modes]

    new = np.array([(int(n), int(m)) for n, m in new_modes], dtype=np.intc)
    return np.unique(np.vstack((modes, new)), axis=0)


def _check_maxtem(maxtem):
    if maxtem < 0 or (
        hasattr(maxtem, "is_integer")
        and not maxtem.is_integer()
        and not isinstance(maxtem, numbers.Integral)
    ):
        raise ValueError("Argument maxtem must be a non-negative integer.")
