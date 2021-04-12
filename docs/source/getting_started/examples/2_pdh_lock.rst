.. _example_locking:

Example 2 - A Pound Drever Hall Lock
----------------------------------------
In order to maintain the resonance condition,
often optical resonators are locked.
Optical resonators do not always need
to be locked in Finesse as the mirrors
can be placed at the operating point exactly.
However, some effects such as beam shape distortions
drag the operating point of the resonator and in
these instances is valuable to simulate the locking loop.

In this simple example, a two mirror cavity will
be locked using a simple loop, using the Pound,
Drever, and Hall technique :cite:`drever83`. We
will move the end mirror and watch the simulation
adjust the position of the input mirror to
maintain the operating point.

The optical setup
*******************
The optical setup
and kat code are shown below,

.. seealso:: Section 8.10 of :cite:`LivingReview` for background information on resonator length sensing and control.

.. image:: images/fabry_perot_example2.svg


.. jupyter-execute::

    import finesse
    finesse.init_plotting()
    from finesse import Model

    model = Model()
    model.parse("""
    laser i1 P=1 f=0
    space s1 portA=i1.p1 portB=eo1.p1
    modulator eo1 15M 0.7 order=3
    space s2 portA=eo1.p2 portB=m1.p1
    mirror m1 R=0.9 T=0.1
    space s3 portA=m1.p2 portB=m2.p1 L=1
    mirror m2 R=0.9 T=0.1

    power_detector_dc refl node=m1.p1.o
    power_detector_dc trans node=m2.p2.o
    """)

.. seealso:: :ref:`simple_example` for an introduction to modeling a simple cavity.

Optimizing the Demodulation Phase
**********************************
We can then create a number of power detectors with different
demodulation phases and inspect to see which one is optimal.

.. jupyter-execute::

    import numpy as np
    phases = np.linspace(0,90,endpoint=True,num=6)
    for phase in phases:
        model.parse(f"power_detector_demod_1 pdh{phase:.0f} "+
                    f"node=m1.p1.o f=&eo1.f phase={phase:.0f}")

The demodulation frequency of the photodiode is linked to the
modulation frequency of the electro-optic modulator using a reference (see :ref:`syntax`). As you can see below, if we scan the cavity we see error signal cross zero at the operating point. We
also see the resonance peaks for the sidebands created by the EOM.

.. jupyter-execute::

    model.parse("xaxis(m2.phi, lin, -100, 100, 400)")
    model.run().plot()

We can see that a demodulation phase of 18 degrees produces a
reasonable error signal.

If required, we can compute the error signal
by producing many detectors at different phases and computing
the gradient of the error signal, as shown below.

.. jupyter-execute::

    # Remove the old detectors
    def remove_demod_pds(verbose=True):
        for el in model.elements:
            if el.startswith('pdh'):
                model.remove(el)
                if verbose: print(f'Removed {el}')

    remove_demod_pds()

    # Create another array of phases
    phases = np.arange(0,90,1)
    for phase in phases:
        model.parse(f"power_detector_demod_1 pdh{phase:.0f} "+
                    f"node=m1.p1.o f=&eo1.f phase={phase:.0f}")

    # Produce measure at 3 points
    # +/- 1 degree and 0
    model.parse("xaxis(m2.phi, lin, -1, 1, 2)")
    out = model.run()

    # Calculate the gradient of the error signal
    grad = []
    for phase in phases:
        var = out[f'pdh{phase}']
        grad.append((var[0] - var[-1])/2)

    # Find the maximum gradient
    grad = np.array(grad)
    idxmax = np.argmax(np.abs(grad))
    print(f'Maximum error signal gradiant occurs at {phases[idxmax]} degrees')

    # Plot
    from matplotlib import pyplot as plt
    plt.plot(phases,grad)
    plt.xlabel('Demodulation Phase [degrees]')
    plt.ylabel('Error Signal Gradiant [arb]')
    pass


Closing the loop
*****************
The cavity can then be locked to the operating point using
the :kat:element:`lock` command. The simulation must be instructed to run the locks before each step, otherwise it will not do this.

.. note::
   The lock command only accepts real inputs and therefore you must specify a demodulation phase for the power detector, so that it outputs real numbers, if you wish to use it in a locking loop.

.. jupyter-execute::

    remove_demod_pds(verbose=False)
    model.parse("""
    power_detector_demod_1 pdh node=m1.p1.o f=&eo1.f phase=9
    lock lock_lenght pdh m1.phi -10 1e-8
    xaxis(m2.phi, lin, 0, 100, 400, pre_step=run_locks())
    """)
    model.run().plot()

As you can see, the position of M1 is now controlled to
maintain the cavity resonance.
