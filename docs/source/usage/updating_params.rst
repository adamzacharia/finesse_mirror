.. _updating_params:
.. include:: /defs.hrst

Updating Model Parameters
==========================

A common |Finesse| recipe is to produce a model out of katscript, run the simulation and then update some parameters and re-run the simulation.

The independent variable
-------------------------
Usually, in each simulation there is a single independent variable which is scanned using :kat:analysis:`xaxis`. This axis would then typically be the xaxis in your plots.

Components
-----------
The optics are available by their name on the :class:`.Model` object. Parameters can be directly updated in the simulation.

.. jupyter-execute::

    import finesse

    kat = finesse.Model()
    kat.parse("""
    # add a Laser named L0 with a power of 1 W
    l L0 P=1

    # space attaching L0 <-> ITM with length of 0 m (default)
    s s0 L0.p1 ITM.p1

    # input mirror of cavity
    m ITM R=0.99 T=0.01
    """)

    print(type(kat.ITM))
    print(f'The ITM RoC is currently {kat.ITM.Rcx.value:.1f} m in x and {kat.ITM.Rcy.value:.1f} m in y')
    kat.ITM.Rcx = 20
    kat.ITM.Rcy = 25
    print(f'The ITM RoC is currently {kat.ITM.Rcx.value:.1f} m in x and {kat.ITM.Rcy.value:.1f} m in y')

See the :class:`.components.mirror.Mirror` documentation for a full list of methods.

Spaces
-------
Spaces are not available on the :class:`.Model` name-space by default, to prevent name-space pollution. However, they can be updated quite easily from the :attr:`.Model.elements` dictionary.

.. jupyter-execute::

    print(f"Input space is currently: {kat.elements['s0'].L.value:.1f} m")
    kat.elements['s0'].L = 5
    print(f"Input space is currently: {kat.elements['s0'].L.value:.1f} m")

..
    (disabled until unparsing works again)
    Outputting Updated katscipt
    ----------------------------
    The updated katscript can be easily output by calling :meth:`.Model.unparse`

    .. jupyter-execute::

        print(kat.unparse())

    This is a useful textual way of storing the model, for use in version controlled environments.
