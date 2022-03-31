import typing
from ..datastore import hasfield, getfield, setfield


def issubtype(cls, annotation):
    """Check that `cls` is compatible with typing annotation `annotation`.

    Parameters
    ----------
    cls : type
        The type to check for membership of `annotation`.

    annotation : :mod:`typing` type
        The annotation to check.
    """
    if typing.get_origin(annotation) is None:
        # This is not a typing type, but a normal Python type.
        return annotation is cls
    # Maybe a generic.
    return any(issubtype(cls, arg) for arg in typing.get_args(annotation))


class Singleton(type):
    """Metaclass to convert a class into a singleton.

    Notes
    -----
    This is based on https://stackoverflow.com/a/6798042/2251982, but uses the Finesse
    datastore instead of a class attribute to store the existing instance because this
    way it is compatible with the test suite.

    It is best if classes using this metaclass do not accept constructor arguments, as
    these will not be used if there is an existing instance present.
    """

    def __call__(cls, *args, **kwargs):
        if not hasfield(cls):
            setfield(cls, super().__call__(*args, **kwargs))
        return getfield(cls)
