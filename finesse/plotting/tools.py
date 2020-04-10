def add_colorbar(im, aspect=30, pad_fraction=0.5, **kwargs):
    """Adds a vertical color bar to an image plot.

    Parameters
    ----------
    im : :class:`matplotlib.image.AxesImage`

      An image plot, i.e. return value of a call to ``plt.imshow()``.

    Returns
    -------
    Handle to the colorbar.
    """
    import matplotlib.pyplot as plt
    from mpl_toolkits import axes_grid1

    divider = axes_grid1.make_axes_locatable(im.axes)
    width = axes_grid1.axes_size.AxesY(im.axes, aspect=1.0 / aspect)
    pad = axes_grid1.axes_size.Fraction(pad_fraction, width)
    current_ax = plt.gca()
    cax = divider.append_axes("right", size=width, pad=pad)
    plt.sca(current_ax)
    return im.axes.figure.colorbar(im, cax=cax, **kwargs)
