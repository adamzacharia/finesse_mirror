"""
Plotting tools for Finesse, providing convenient style templates for
:mod:`matplotlib.pyplot` and functions for quick visualisation of detector
and/or probe outputs.
"""

import os

def list_styles():
    """Lists all the styles (``.mplstyle`` files) available
    to use.

    Returns
    -------
    list
        A list containing the names of all available styles.
    """
    return [
        os.path.splitext(f)[0]
        for f in os.listdir(__file__.replace('__init__.py', '_styles/'))
        if f.endswith('.mplstyle')
    ]

def use(style):
    """Sets :mod:`matplotlib.pyplot` parameters to use the given style type.

    See :func:`.list_styles` for a list of all available styles.

    Parameters
    ----------
    style : str
        Name of the style to use.

    Examples
    --------
    To set-up your plots to use the ``default.mplstyle`` style-sheet, simply
    write::

        import finesse.plotting as fplt
        fplt.use('default')
    """
    import matplotlib.pyplot as plt
    plt.style.use(
        __file__.replace('__init__.py', '_styles/') + style + '.mplstyle'
    )
