"""Miscellaneous utility functions for any part of Finesse."""

import abc
import functools
import re
from itertools import combinations, tee

import numpy as np


def calltracker(func):
    """Decorator used for keeping track of whether the
    current state is inside the decorated function or not.

    Sets an attribute `has_been_called` on the function which
    gets switched on when the function is being executed and
    switched off after the function has returned. This allows
    you to query ``func.has_been_called`` for determining whether
    the code being executed has been called from within `func`.
    """

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        wrapper.has_been_called = True
        out = func(*args, **kwargs)
        wrapper.has_been_called = False

        return out

    wrapper.has_been_called = False
    return wrapper


def construct_grids(**kwargs):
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
        Parameters with their value(s).

    Returns
    -------
    formed : dict
        A new dictionary with updated values from `kwargs`, or just
        `kwargs` itself if the number of array-like values in `kwargs`
        is less than two.

    changed : bool
        Flag indicating whether any meshgrids were constructed.
    """
    changed = False  # were any meshgrids constructed?
    n_arrays = sum(isinstance(v, np.ndarray) for v in kwargs.values())
    if n_arrays < 2:  # cannot form any meshgrids with fewer than 2 arrays
        return kwargs, changed

    combos = list(combinations(kwargs.items(), n_arrays))

    values = {}
    for kv_pairs in combos:
        ks = [kvp[0] for kvp in kv_pairs]  # parameter names
        vs = [kvp[1] for kvp in kv_pairs]  # parameter values

        if all(isinstance(v, np.ndarray) for v in vs):
            vs = np.meshgrid(*vs)
            for k, v in zip(ks, vs):
                values[k] = v

            changed = True
        else:
            for k, v in zip(ks, vs):
                if k not in values:
                    values[k] = v

    return values, changed


def valid_name(name):
    """Validate the specified name."""
    return re.compile("^[a-zA-Z_][a-zA-Z0-9_]*$").match(name)


def check_name(name):
    """Checks the validity of a component or node name.

    A name is valid if it contains only alphanumeric characters and underscores, and is
    not empty.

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
    ValueError
        If `name` contains non-alphanumeric / underscore characters.
    """
    if not valid_name(name):
        raise ValueError(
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


def ngettext(n, fsingle, fplural, sub=True):
    """Get the singular or plural form of the specified messages based on n.

    Simplified version of the Python standard library function :class:`gettext.ngettext`.

    Parameters
    ----------
    n : int
        The number to use to decide which form to return.

    fsingle, fplural : str
        Single and plural templates.

    sub : bool, optional
        Substitute `n` into the templates; defaults to True.
    """
    if n == 1:
        return fsingle % n if sub else fsingle
    return fplural % n if sub else fplural


def option_list(sequence, final_sep="or"):
    """Build a list from `sequence` with commas and a final "or"."""
    if len(sequence) <= 1:
        return "".join(sequence)

    if len(sequence) == 2:
        return f"{sequence[0]} {final_sep} {sequence[1]}"

    commasep = ", ".join(sequence[:-1])
    return f"{commasep} {final_sep} {sequence[-1]}"


class Singleton(abc.ABCMeta):
    """Metaclass implementing the singleton pattern.

    This ensures that there is only ever one instance of a class that inherits this one.

    This is a subclass of ABCMeta so that it can be used as a metaclass of a subclass of an ABCMeta
    class.
    """

    # Mapping of children by class.
    _instances = {}

    def __call__(cls, *args, **kwargs):
        if cls not in cls._instances:
            # No instance yet, so create it.
            cls._instances[cls] = super().__call__(*args, **kwargs)

        return cls._instances[cls]
