"""Utility functions related to component objects."""


def refractive_index(port, symbolic=False):
    """Obtains the refractive index of the space attached to
    the port/node `port`.

    Parameters
    ----------
    port : :class:`.Port` or :class:`.Node`
        Port or node.

    Returns
    -------
    nr : float
        The refractive index of the space attached to the port / node.
        Returns unity if no space is present.
    """
    space = port.space
    if space is not None:
        if symbolic:
            nr = space.nr.ref
        else:
            nr = space.nr.eval()
    else:
        nr = 1

    return nr
