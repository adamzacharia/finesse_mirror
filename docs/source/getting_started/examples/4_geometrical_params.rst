.. _example4:

Example 4 - Extracting Geometrical Parameters
-----------------------------------------------
LIGO document `DCC-T1900708 Cavity Tilts & Shifts <https://dcc.ligo.org/LIGO-T1900708>`_
discusses the differences between the geometrical model and the modal model used by
Finesse. This example discusses how to extract these geometrical parameters in Finesse3.

Geometrical Parameters
***********************
Chapter 19 of :cite:`siegman` provides the following relations for the cavity axis tilt
and shift as a function of the mirror alignments.

.. math::

    \Delta x_1 = \frac{g_2}{1-g_1\cdot g_2}L\cdot \theta_1 - \frac{1}{1- g_1\cdot
    g_2}L\cdot\theta_2

    \Delta x_2 = \frac{1}{1-g_1\cdot g_2}L\cdot \theta_1  - \frac{g_1}{1-g_1\cdot
    g_2}L\cdot \theta_2\


We consider the case of a hemispherical cavity, where the input coupler is the flat
mirror and the output coupler is the curved mirror. The combinations are shown below:

.. image:: images/misalignment_diagram.*

We can output these parameters as a function of tilt at the
