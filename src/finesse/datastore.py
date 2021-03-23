"""Finesse datastore tools.

The datastore is intended for objects that should be cached during the execution of the
current Python kernel. Code typically uses this instead of the more bug-prone singleton
pattern (see #260).
"""

_DATASTORE = {}


def invalidate(key=None):
    """Invalidate the datastore."""
    if key is None:
        _DATASTORE.clear()
    else:
        del _DATASTORE[key]


def init_singleton(cls, *args, **kwargs):
    """Instantiate `cls` and return the object for the current and future calls."""
    if cls not in _DATASTORE:
        _DATASTORE[cls] = cls(*args, **kwargs)
    return _DATASTORE[cls]


def has_singleton(cls):
    return cls in _DATASTORE


def invalidate_singleton(cls):
    invalidate(cls)
