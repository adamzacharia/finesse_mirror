.. include:: /defs.hrst

.. _legacy_syntax:

=================
Finesse 2 support
=================

Supported legacy syntax
=======================

|Finesse| 3 supports most common |Finesse| 2 syntax via its legacy parsing mode. Legacy
parsing is available either via the :ref:`cli` (using :option:`kat3 run --legacy`) or in
Python using :meth:`.Model.parse_legacy` or :meth:`.Model.parse_legacy_file`.

The |Finesse| 2 syntax supported by the legacy parser is listed below. Directives not
listed below are not supported. The supported parameters for each directive can be found
in the |Finesse| 2 `manual <http://www.gwoptics.org/finesse/download/manual.pdf>`__.

.. warning::

    Support for |Finesse| 2 script support is only provided as a convenience to assist
    in transitioning to |Finesse| 3. New scripts should always be written in |Finesse| 3
    script.

Components
----------

``bs``, ``bs1``, ``bs2``, ``beamsplitter``
    Beam splitter.

``cav``, ``cavity``
    Cavity.

``dbs``
    Directional beam splitter.

``gauss``, ``gauss*``
    Gaussian beam parameter.

``gouy``
    Gouy phase.

``isol``, ``diode``
    Isolator.

``l``, ``laser``, ``light``
    Laser (input light).

``lens``
    Lens.

``lock``, ``lock*``
    Lock.

``mask``
    Mask.

``mod``
    Modulator.

``m``, ``m1``, ``m2``, ``mirror``
    Mirror.

``sq``
    Squeezer.

``s``
    Space.

``tem``
    Input power mode coefficients.

``variable``
    Variable.

Detectors
---------

``ad``
    Amplitude detector.

``beam``
    Beam detector.

``bp``
    Beam property detector.

``xd``
    Motion detector.

``pd``, ``pd*``, ``pd1`` ... ``pd9``
    Power detector, with optional demodulation.

``qnoised``, ``qnoisedS``
    Quantum noise detector.

``qshot``, ``qshotS``
    Quantum shot noise detector.

Commands
--------

``attr``
    Attribute.

``const``
    Constant.

``freq``
    Source frequency.

``fsig``
    Signal frequency.

``func``
    Function.

``lambda``, ``lambda0``
    Carrier wavelength.

``maxtem``
    Maximum TEM.

``pdtype``
    Photodetector type.

``phase``
    Gouy phase mode.

``put``, ``put*``
    Update component parameter.

``retrace``
    Retrace.

``startnode``
    Tracing start node.

``scale``
    Scale output.

``set``
    Variable definition.

Axes
----

``noxaxis``
    Ignore xaxis commands.

``xaxis``, ``x2axis``, ``x3axis``
    Single, double or triple parameter simulation axis.

``yaxis``
    Y-axis scaling.

.. _internal_differences:

Internal differences from Finesse 2
===================================

Modulator sideband amplitudes
-----------------------------

|Finesse| 2 uses a Bessel function routine optimised for speed of calculation. This
causes modulator field amplitudes to be incorrect by a small amount only for extreme
values of modulation depth when more than one modulation is performed. |Finesse| 3 uses
a correct implementation, and so will differ from |Finesse| 2 slightly.

The following table lists the modulation indices for which |Finesse| 2's error is
distinguishable from numerical noise (greater than :math:`10^{-14}`):

================  ===========================
Order, :math:`n`  Modulation index, :math:`m`
================  ===========================
1                 Always Correct
2                 :math:`0.482 \le m \le 2.0`
3                 :math:`0.958 \le m \le 3.0`
4                 :math:`2.128 \le m \le 4.0`
5                 :math:`2.920 \le m \le 5.0`
================  ===========================
