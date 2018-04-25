.. _simple_example:

A Simple Example
================

The best way to familiarise yourself with PyFinesse is with example models. In this
section we will cover the simple case of modelling resonances in a Fabry-Perot cavity
as a starting point.

The Optical Configuration
-------------------------

In the figure below we show the layout that we want to model. This consists of an input
laser incident upon a two-mirror optical cavity. Measuring the reflected, transmitted
and circulating power requires the use of three photodiodes - PD\ :sub:`refl`, PD\ :sub:`trans`
and PD\ :sub:`circ`, respectively.

.. figure:: ../../resources/fabry_perot.png
    :align: center

To find the resonances of this cavity we can either change the tuning(s) of the mirrors
or scan over the frequency of the input laser. In this case we will alter the tuning of
the end test mass (ETM) in the range :math:`\phi_{\mathrm{ETM}} \in [-450^{\circ}, 90^{\circ}]` to
show multiple (repeated) resonances.

The PyFinesse Model
-------------------

To represent the above layout with a PyFinesse model we can write the following code:

.. code-block:: python

    from pyfinesse import Model
    from pyfinesse.components import Laser, Mirror
    from pyfinesse.detectors import Photodiode
    from pyfinesse.commands import XAxis

    # components
    lsr = Laser(name='lsr')
    lsr.P = 1.0 # setting laser power to 1W
    itm = Mirror(name='itm', R=0.9, T=0.1)
    etm = Mirror(name='etm', R=0.9, T=0.1)
    # detectors
    pd_refl = Photodiode(name='pd_refl')
    pd_trns = Photodiode(name='pd_trns')
    pd_circ = Photodiode(name='pd_circ')
    model = Model()
    model.add([lsr, itm, etm, pd_refl, pd_trns, pd_circ])
    # connect components and detectors
    model.connect(lsr, 1, itm, 1)
    model.connect(itm, 2, etm, 1, L=1.0) # space of length 1.0 m in cavity
    model.connect(itm, 1, pd_refl, 1)
    model.connect(itm, 2, pd_circ, 1)
    model.connect(etm, 2, pd_trns, 1)
    xax = XAxis(etm, 'phi') # we want to change the tuning of the end mirror
    xax.lower = -450
    xax.upper = 90
    xax.steps = 1000
    model.add(xax)
    out = model.run()

Plotting the Outputs
--------------------

We can plot the output data from this simulation by simply calling the ``plot`` function
on our ``out`` object. Below is shown the resulting figure from these simulation data.

.. figure:: sample_resonances.png