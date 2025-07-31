.. include:: /defs.hrst

.. _readouts_tf_example:


Readouts for frequency domain analysis
**************************************

As seen in the previous section we can manually compute single input to multiple output
(SIMO) transfer functions with a few lines of KatScript. If we wanted to inject multiple
signals separately from one another to compute a full multiple input multiple output
(MIMO) it can get awkward with the manual method. This would require adding and removing
signal generators in some for-loop, then concatenating all the results together.

In |Finesse| 3 we have introduced the :ref:`Readout <readouts>` component. This is a mix
of a detector and a component. It has one optical port for light to be incident on, then
it can have one or several output electrical ports. This means instead of taking
transfer functions from some signal generator to a detector, we can specify the
electrical or mechanical nodes to inject a signal at, then simply read the result out at
another node.

Several readout components exist:

 - :class:`~finesse.components.readout.ReadoutDC`: A DC photodiode readout with a single
   ``readout.DC.o`` signal node
 - :class:`~finesse.components.readout.ReadoutRF`: A single RF demodulated readout which
   has ``I`` and ``Q`` demodulated signals

Consider a similar example to what we discussed in the previous section: a laser beam
reflected from a mirror far away then back on to a photodiode. Instead of specifying a
power detector :kat:element:`pd1` we now use a :kat:element:`readout_dc` component which
we'll call ``REFL``.
This models a photodiode which measures signal fluctuations and converts it into an
electrical output at the port ``REFL.DC``. You'll notice in this we do not need to
specify the signal frequency like we did previously with :kat:element:`pd1`

.. jupyter-execute::

    import finesse
    finesse.init_plotting()

    model = finesse.Model()
    model.parse("""
    l l1 P=1
    s s1 l1.p1 m1.p1 L=10k
    m m1 R=1 T=0
    readout_dc REFL l1.p1.i

    butter current_drive 1 lowpass 5k
    link(current_drive, l1.amp)

    fsig(1)
    """)

Now we introduce a new analysis that can be performed on a model, the
:kat:analysis:`frequency_response` action. This single action allows you to inject multiple
signals and read them out at multiple outputs over a generic frequency vector. Above we
use the ``geomspace(start, stop, steps)`` (see also :func:`numpy.geomspace`) to create
a logarithmic vector (:func:`numpy.linspace` is also available as well as specify
arbitrary ones, e.g. ``[1, 10, 11.5, 18]``). Next we provide an array of inputs nodes,
followed by an array (or singular in this case) output node.

.. jupyter-execute::

    sol = model.run("""
        frequency_response(
            geomspace(100, 100k, 100),       # frequency vector
            [current_drive.p1.i, l1.amp.i],  # injection nodes
            REFL.DC.o                        # output nodes
        )
    """)
    # sol.plot() defaults to .plot_inputs
    sol.plot_inputs();

.. jupyter-execute::

    sol.plot_outputs(); # alternate plot method

.. note::
    In cases where a port only has a single node you can just write the port for
    shorthand ``REFL.DC.o`` is equivalent to ``REFL.DC`` when some element or command
    expects a node.

Computing frequency domain responses is a key feature of |Finesse|, much more
details can be found in the following section on the variety of analyses that
can be performed, :ref:`frequency_response_actions`.
