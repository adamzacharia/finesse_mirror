def add_colorbar(im, **kwargs):
    """Adds a vertical color bar to an image plot.

    Parameters
    ----------
    im : :class:`matplotlib.image.AxesImage`

      An image plot, e.g. return value of a call to ``plt.imshow()``.

    Returns
    -------
    Handle to the colorbar.
    """
    ## Credit to: https://joseph-long.com/writing/colorbars/
    from mpl_toolkits.axes_grid1 import make_axes_locatable
    import matplotlib.pyplot as plt

    last_axes = plt.gca()
    ax = im.axes
    fig = ax.figure
    divider = make_axes_locatable(ax)
    cax = divider.append_axes("right", size="5%", pad=0.05)
    cbar = fig.colorbar(im, cax=cax, **kwargs)
    plt.sca(last_axes)
    return cbar
