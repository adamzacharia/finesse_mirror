.. include:: /defs.hrst

.. _readouts:

========
Readouts
========

.. contents::
   :depth: 2
   :local:
   :backlinks: none


Readouts are a hybrid component in |Finesse| 3 which combine together both a detector
and an optical component. In essence, they represent a photodetector or some other
measurement device that produces an electronic signal.

Readouts have one or more optical ports that are coupled to electrical ports. This
coupling represents the calculation done in a
:class:`finesse.detectors.powerdetector.PowerDetector` for the `ReadoutDC` and a
:class:`finesse.detectors.powerdetector.PowerDetectorDemod1` for the `ReadoutRF`.

These electrical ports have two main usecases:

- Calculating transfer functions with the
  :class:`finesse.analysis.actions.lti.FrequencyResponse` action, see
  :ref:`readouts_tf_example`
- Modelling :ref:`closed loop systems <closing_loops>` by taking the output at the electrical node and feeding,
  (optionally) filtering it and feeding it back into another component's electrical
  port. The loop is usually closed with :ref:`example_lock_actions`. Filters can be
  found in :mod:`finesse.components.electronics`

Readouts can be connected to the model in two different ways:

- *Detector-style* by using the ``optical_node`` argument. This allows you to place the
  Readout anywhere in your model and to place multiple readouts on the same optical
  node.
- *Component-style* by using a :class:`finesse.components.space.Space` or the
  :meth:`finesse.model.Model.link` method to connect the optical node of the readout to
  another optical_node in your model. Since |Finesse| only allows a port to be connected
  to one other port, you can only connect one readout per port.

.. jupyter-execute::

    from finesse import Model
    from finesse.components import Laser, ReadoutDC, ReadoutRF

    # Detector style
    model = Model()
    l1 = model.add(Laser("l1"))
    readout1 = model.add(ReadoutDC("readout1", optical_node=l1.p1))
    readout2 = model.add(ReadoutDC("readout2", optical_node=l1.p1))

    # readout 'borrows' nodes
    print(f"{readout1.p1.i=}")
    print(f"{readout1.p1.o=}")
    print(f"{readout2.p1.i=}")
    print(f"{readout2.p1.o=}")

Above you see that the readout only 'borrows' the nodes of the port it is connected to
and this 'borrowing' can be done as many times as you want.

Alternatively you can connect explicitly:

.. jupyter-execute::

    # Component style
    model = Model()
    l1 = model.add(Laser("l1"))
    readout1 = model.add(ReadoutDC("readout1"))
    model.link(l1.p1, readout1.p1, verbose=True)

But this does not allow you to connect a second readout to the same port:

.. jupyter-execute::
    :raises:

    readout2 = model.add(ReadoutDC("readout2"))
    model.link(l1.p1, readout2.p1, verbose=True)

.. warning::
    Mixing the two styles will lead to an exception and the following should be avoided:

    .. code-block:: katscript

        l l1
        ReadoutDC readout l1.p1.o
        link(l1.p1, readout.p1)

The ``output_detectors`` argument can be used to add relevant detectors to the solution
object:

- ``ReadoutDC``: A ``Powerdetector`` and a ``QuantumShotNoiseDetector`` will be added pointing
  to ``ReadoutDC.p1.i``

.. jupyter-execute::

    model = Model()
    l1 = model.add(Laser("l1"))
    readout = model.add(ReadoutDC("readout", optical_node=l1.p1, output_detectors=True))
    sol = model.run()
    for det in sol.detectors:
        print(det, sol[det])

- ``ReadoutRF``: Two ``PowerDetectorDemod1`` (``I`` and ``Q`` quadratures), a ``PowerDetector``
  and a ``QuantumShotNoiseDetectorDemod1``

.. jupyter-execute::

    model = Model()
    l1 = model.add(Laser("l1"))
    readout = model.add(
        ReadoutRF("readout", optical_node=l1.p1.o, output_detectors=True)
    )
    sol = model.run()
    for det in sol.detectors:
        print(det, sol[det])

Note that the quantum detectors will only be added if you are running a signal model
(sgen or frequency response)

.. note::

    Currently ``output_detectors`` only makes detectors appear in ``Solution`` objects, and
    there will be no detectors listed in :meth:`finesse.model.Model.detectors`.


DC readout
==========


.. figure:: /images/readoutdc.svg

    Nodes and ports overview

.. kat:element:: readout_dc


RF photodetector readout
========================


.. figure:: /images/readoutrf.svg

    Nodes and ports overview


.. figure:: /images/PDH-scheme.svg

    In this control loop, the `ReadoutRF` represents a combination of the
    oscillator, mixer and photodetector.

.. kat:element:: readout_rf
