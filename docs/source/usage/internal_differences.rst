.. include:: ../defs.hrst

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
