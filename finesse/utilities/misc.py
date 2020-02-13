"""Miscellaneous utility functions for any part of Finesse."""

import re
from itertools import combinations, tee

import numpy as np


def construct_grid(**kwargs):
    """Constructs N-dimensional meshgrids from the arguments
    provided.

    If a combination of parameters in the keyword-arguments are
    all of type :class:`numpy.ndarray`, then a meshgrid is formed
    from these arguments. The dictionary returned from this function
    contains the parameter names with updated values (i.e. grids).

    Note that for each combination, if any of the parameters in the
    combo are not :class:`numpy.ndarray` instances then the entry in
    the returned dictionary for these parameters is unchanged from
    the value passed in.

    Parameters
    ----------
    kwargs : keyword-arguments
        Parameters with its value(s).

    Returns
    -------
    out : dict
        A new dictionary with updated values from `kwargs`.
    """
    # TODO (sjr) expand this to allow construction of N-dimensional
    #            meshgrids - need ndim arg and change in for loop
    #            logic below
    combs = list(combinations(kwargs.items(), 2))

    values = {}
    for (k1, v1), (k2, v2) in combs:
        if all(isinstance(v, np.ndarray) for v in [v1, v2]):
            v1, v2 = np.meshgrid(v1, v2, sparse=True)
            values[k1] = v1
            values[k2] = v2
        else:
            if k1 not in values:
                values[k1] = v1
            if k2 not in values:
                values[k2] = v2

    return values


def valid_name(name):
    return re.compile("^[a-zA-Z0-9_]*$").match(name)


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
    if not valid_name(name):
        raise Exception(
            "Name `{}` is not valid. Alphanumeric and underscores only".format(name)
        )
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


def find(x, value):
    """Finds `value` in the list `x` and returns its index, returning
    `None` if `value` is not in the list."""
    try:
        return x.index(value)
    except ValueError:
        return None


def find_nearest(x, value, index=False):
    idx = np.argmin(np.abs(x - value))
    if index:
        return idx
    return x[idx]
