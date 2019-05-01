"""Utility functions related to component objects."""

def attached_refractive_indices(curr_node, next_node, to_comp):
    """Obtains the refractive indices of the spaces attached
    to `curr_node` and `next_node` if `to_comp` is not an
    instance of :class:`.Space`.

    If `to_comp` is a :class:`.Space` instance, then this function
    just returns the refractive index of `to_comp` (as a 2-tuple).

    Parameters
    ----------
    curr_node : :class:`.Node`
        Current node.

    next_node : :class:`.Node`
        Next node.

    to_comp : Derived class of :class:`.Connector`
        Component associated with `curr_node` and `next_node`.

    Returns
    -------
    nr : tuple
        A two-element tuple containing the refractive indices
        of the spaces attached to each node.
    """
    from ..components import Space

    curr_node_nr = 1.0
    next_node_nr = 1.0
    if not isinstance(to_comp, Space):
        curr_space = curr_node.attached_space
        next_space = next_node.attached_space

        if curr_space is not None:
            curr_node_nr = curr_space.nr
        if next_space is not None:
            next_node_nr = next_space.nr
    else:
        curr_node_nr = to_comp.nr
        next_node_nr = to_comp.nr
    return curr_node_nr, next_node_nr
