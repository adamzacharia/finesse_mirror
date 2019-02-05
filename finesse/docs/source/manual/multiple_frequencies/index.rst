.. _multi_freq_manual:

Light with multiple frequency components
========================================

So far we have considered the electromagnetic field to be
monochromatic. This has allowed us to compute light-field amplitudes
in a quasi-static optical setup. In this section, we introduce the
frequency of the light as a new degree of freedom. In fact, we
consider a field consisting of a finite and discrete number of
frequency components. We write this as

.. math::
    E(t,z)=\sum_{j}~a_{j}~\exp\left(\mathrm{i}\,(\omega_j \,t -k_jz)\right),

with complex amplitude factors :math:`a_{j}`, :math:`\omega_j` as the angular
frequency of the light field and :math:`k_j=\omega_j/c`. In many cases the
analysis compares different fields at one specific location only, in
which case we can set :math:`z=0` and write

.. math::
    E(t)=\sum_{j}~a_{j}~\exp\left(\mathrm{i}\, \omega_j \,t\right).

In the following sections the concept of light modulation is
introduced. As this inherently involves light fields with multiple
frequency components, it makes use of this type of field
description. Again we start with the two-mirror cavity to illustrate
how the concept of modulation can be used to model the effect of
mirror motion.

.. _fig_modulation:
.. figure:: images/modulationb-external.*
    :align: center
.. figure:: images/modulation-external.*
    :align: center

    Example traces for phase and amplitude modulation: the
    upper plot a) shows a phase-modulated sine wave and the lower
    plot b) depicts an amplitude-modulated sine wave. Phase
    modulation is characterised by the fact that it mostly affects
    the zero crossings of the sine wave. Amplitude modulation
    affects mostly the maximum amplitude of the wave. The equations
    show the modulation terms in red with :math:`m` the modulation index
    and :math:`\Omega` the modulation frequency.

.. toctree::
    :maxdepth: 1

    modulation_light_fields
    phase_modulation
    frequency_modulation
    amplitude_modulation
