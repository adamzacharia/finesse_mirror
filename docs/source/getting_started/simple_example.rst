.. _simple_example:

A Simple Example
================

The best way to familiarise yourself with Finesse is with example models. In this
section we will cover the simple case of modelling resonances in a Fabry-Perot cavity
as a starting point.

The Optical Configuration
-------------------------

In the figure below we show the layout that we want to model. This consists of an input
laser incident upon a two-mirror optical cavity. Measuring the reflected, transmitted
and circulating power requires the use of three photodiodes - PD\ :sub:`refl`, PD\ :sub:`trans`
and PD\ :sub:`circ`, respectively.

.. figure:: images/fabry_perot.png
    :align: center

To find the resonances of this cavity we can either change the tuning(s) of the mirrors
or scan over the frequency of the input laser. In this case we will alter the tuning of
the input test mass (ITM) in the range :math:`\phi_{\mathrm{ITM}} \in [-180^{\circ}, 180^{\circ}]` to
show multiple (repeated) resonances.

The Finesse Model
-----------------

To represent the above layout with a Finesse model we can write the following Python code::

    import finesse

    ifo = finesse.parse("""
    l L0 P=1

    s s0 L0.p1 ITM.p1

    m ITM R=0.99 T=0.01
    s CAV ITM.p2 ETM.p1 L=1
    m ETM R=0.99 T=0.01

    xaxis &ITM.phi (-180) (180) 400

    pd refl ITM.p1.o
    pd circ ETM.p1.i
    pd trns ETM.p2.o
    """)

This creates a model of a Fabry-Perot cavity with a length of 1 metre and equal reflectivities on both
the input mirror and end mirror. The input laser power is set to 1 W.

Plotting the Outputs
--------------------

To run this model and plot the outputs from the power-detectors we can simply write::

    out = ifo.run()
    out.plot(logy=True)

The ``logy`` flag passed to the plot method here tells the plotting routines to use a log-scale
on the y-axis of any produced figures.

The figure produced from this example is shown below.

.. figure:: images/simple_example_output.png
    :align: center
