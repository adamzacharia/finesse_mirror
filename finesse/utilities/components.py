"""Utility functions related to component objects."""


def refractive_indices(curr, nxt, symbolic=False):
    """Obtains the refractive indices of the spaces attached to
    the ports/nodes `curr` and `nxt`.

    Parameters
    ----------
    curr : :class:`.Port` or :class:`.Node`
        Current port or node.

    nxt : :class:`.Port` or :class:`.Node`
        Next port or node.

    Returns
    -------
    nr : tuple
        A two-element tuple containing the refractive indices
        of the spaces attached to each port/node.
    """
    nr1 = 1.0
    nr2 = 1.0

    curr_space = curr.space
    next_space = nxt.space

    if curr_space is not None:
        if symbolic:
            nr1 = curr_space.nr.ref
        else:
            nr1 = curr_space.nr.eval()
    if next_space is not None:
        if symbolic:
            nr2 = next_space.nr.ref
        else:
            nr2 = next_space.nr.eval()

    return nr1, nr2
