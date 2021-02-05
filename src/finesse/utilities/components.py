"""Utility functions related to component objects."""


def refractive_index(port, coupled_port=None, symbolic=False):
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
        # TODO (sjr) Instead of below: Check if the port/node owner is a Beamsplitter
        #            and get the refractive index associated with the node on the same
        #            side of the surface as this port/node
        if coupled_port is not None:
            space = coupled_port.space
            if space is None:
                # FIXME (sjr) This should probably raise an exception but parsing
                #             (at least for legacy files) means that both spaces
                #             can be None initially somehow when symbolising
                #             Beamsplitter ABCD matrices
                nr = 1
            else:
                if symbolic:
                    nr = space.nr.ref
                else:
                    nr = space.nr.eval()
        else:
            nr = 1

    return nr
