"""Utility functions related to component objects."""

def refractive_indices(curr, next):
    """Obtains the refractive indices of the spaces attached to
    the ports/nodes `curr` and `next`.

    Parameters
    ----------
    curr : :class:`.Port` or :class:`.Node`
        Current port or node.

    next : :class:`.Port` or :class:`.Node`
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
    next_space = next.space

    if curr_space is not None:
        nr1 = curr_space.nr
    if next_space is not None:
        nr2 = next_space.nr

    return nr1, nr2
