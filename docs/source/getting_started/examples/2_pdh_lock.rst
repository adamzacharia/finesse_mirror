.. _example_locking:

Example 2 - A Pound Drever Hall Lock
----------------------------------------
In order to maintain the resonance conition,
often optical resonators are locked.

.. image:: images/fabry_perot.svg

.. jupyter-execute::

    from finesse import Model

    model = Model()
    model.parse("""
    laser i1 P=1 f=0
    space s1 portA=i1.p1 portB=eo1.p1
    modulator eo1 40k 0.3 order=3
    space s2 portA=eo1.p2 portB=m1.p1
    mirror m1 R=0.9 T=0.1
    space s3 portA=m1.p2 portB=m2.p1
    mirror m2 R=0.9 T=0.1

    power_detector_demod_1 pdh node=m1.p1.o f=40k phase=0
    power_detector_dc circ node=m1.p1.o
    """)

.. note::
   The lock command only accepts real inputs and therefore you must speicfy a demodulation phase for the power detector, so that it outputs real numbers, if you wish to use it in a locking loop. `phase=0` is usually a good choice.

into Finesse3 syntax:

.. jupyter-execute::

    model.parse("""
    lock lock_lenght pdh m1.phi -10 1e-8
    xaxis(m2.phi, lin, 0, 100, 400, pre_step=run_locks())

    """)
    out = model.run()
    out.plot()
