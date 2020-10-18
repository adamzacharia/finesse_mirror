"""Miscellaneous utility functions for any part of Finesse."""

import abc
import functools
import re
from itertools import tee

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


def is_iterable(obj):
    """Reliable check for whether an object is iterable.

    Returns
    -------
    flag : bool
        True if `obj` is iterable, False otherwise.
    """
    try:
        iter(obj)
    except Exception:
        return False
    else:
        return True


def graph_layouts():
    """Available NetworkX graph plotting layouts."""
    import inspect
    import networkx

    # Excluded layouts.
    excluded = (
        "rescale",
        # These layouts need the network to first be grouped into sets.
        "bipartite",
        "multipartite_layout",
    )
    layouts = {}
    suffix = "_layout"

    for name, func in inspect.getmembers(networkx.drawing.layout, inspect.isfunction):
        if name.startswith("_") or not name.endswith(suffix):
            # Not a public layout.
            continue

        # Strip the "_layout" part.
        name = name[: -len(suffix)]

        if name in excluded:
            continue

        layouts[name] = func

    return layouts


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
