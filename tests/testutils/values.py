"""Value utilities for tests."""

import numpy as np


def maybe_eval(value):
    """Call eval() on `value` if it supports it, otherwise return as-is."""
    try:
        value = value.eval()
    except AttributeError:
        pass

    return value


def recursive_eval(array):
    """Evaluate expression array values recursively."""
    if isinstance(array, list):
        return [recursive_eval(item) for item in array]
    elif isinstance(array, np.ndarray):
        return np.array([recursive_eval(item) for item in array])
    else:
        return maybe_eval(array)
