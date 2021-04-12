.. _simple_example:
.. include:: ../../defs.hrst

Example 1 - Simple Cavity
--------------------------

The best way to familiarise yourself with Finesse is with example models. In this
section we will cover the simple case of modelling resonances in a Fabry-Perot cavity
as a starting point.

The Optical Configuration
*************************

In the figure below we show the layout that we want to model. This consists of an input
laser incident upon a two-mirror optical cavity. Measuring the reflected, transmitted
and circulating power requires the use of three photodiodes - PD\ :sub:`refl`, PD\ :sub:`trans`
and PD\ :sub:`circ`, respectively.

.. figure:: images/fabry_perot_example1.*
    :align: center
    :width: 80%

To find the resonances of this cavity we can either change the tuning(s) of the mirrors
or scan over the frequency of the input laser. In this case we will alter the tuning of
the input test mass (ITM) in the range :math:`\phi_{\mathrm{ITM}} \in [-180^{\circ}, 180^{\circ}]` to
show multiple (repeated) resonances.

The |Finesse| Model
*******************

To represent the above layout with a |Finesse| model we can write the following Python code:

.. jupyter-execute::

    import finesse
    finesse.configure(plotting=True)

    kat = finesse.Model()
    kat.parse("""
    # add a Laser named L0 with a power of 1 W
    l L0 P=1

    # space attaching L0 <-> ITM with length of 0 m (default)
    s s0 L0.p1 ITM.p1

    # input mirror of cavity
    m ITM R=0.99 T=0.01

    # intra-cavity space with length of 1 m
    s CAV ITM.p2 ETM.p1 L=1

    # end mirror of cavity
    m ETM R=0.99 T=0.01

    # power detectors on reflection, circulation and transmission
    pd refl ITM.p1.o
    pd circ ETM.p1.i
    pd trns ETM.p2.o

    # scan over the detuning DOF of ITM from -180 deg to +180 deg with 400 points.
    xaxis(ITM.phi, lin, -180, 180, 400)
    """)

This creates a model of a Fabry-Perot cavity with a length of 1 metre and equal reflectivities on
both the input mirror and end mirror. The input laser power is set to 1 W.

Plotting the Outputs
********************

To run this model and plot the outputs from the power-detectors we can simply write:

.. todo::

    The semicolon below is used to stop the stdout output from ``plot()`` below. Ideally it should
    be removed, e.g. once there is a way in jupyter-sphinx to suppress stdout. See
    https://github.com/jupyter/jupyter-sphinx/issues/109.

.. jupyter-execute::

    out = kat.run()
    out.plot(logy=True);

The ``logy`` flag passed to the plot method here tells the plotting routines to use a log-scale
on the y-axis of any produced figures.

Printing Model Information
**************************

There are three options for outputting a textual summary of the model.
Firstly, printing the model directly gives the usual Python object information:

.. jupyter-execute::

    print(kat)

Secondly, you can output a tree view of the nodal network with components as nodes
and connected components as branches. Such a tree can be printed in the following way:

.. jupyter-execute::

    print(kat.component_tree(kat.L0))

The argument to :meth:`~.Model.component_tree` is the component to start from (the tree's `root`).
Any component in the model can be the tree root.

.. note::

    Models that contain cyclic connections (such as Sagnac interferometers) will not show one of the
    connections that would create the cycle, to prevent infinite recursion.

Lastly, the most verbose option is to :meth:`~.Model.unparse` the model. This returns
katscript which can be used to recreate the model.

.. jupyter-execute::

    print(kat.unparse())
