.. _amp_mod:

Amplitude modulation
====================

In contrast to phase modulation, (sinusoidal) amplitude modulation
always generates exactly two sidebands.  Furthermore, a natural
maximum modulation index exists: the modulation index is defined to be
one (:math:`m=1`) when the amplitude is modulated between zero and the
amplitude of the unmodulated field.

If the amplitude modulation is performed by an active element, for
example by modulating the current of a laser diode, the following
equation can be used to describe the output field:

.. math::
    \begin{array}{lcl}
    E&=&E_0~\mEx{\mathrm{i}\,\omega_0\,t}~\Bigl(1+m\cos{\left(\omega_m\,t\right)}\Bigr)\\
    &=&E_0~\mEx{\mathrm{i}\,\omega_0\,t}~\Bigl(1+\frac{m}{2}~\mEx{\mathrm{i}\, \omega_m
   \,t}+\frac{m}{2}~\mEx{-\mathrm{i}\, \omega_m\,t}\Bigr).
    \end{array}


However, passive amplitude modulators (like acousto-optic modulators or
electro-optic modulators with polarisers) can only reduce the amplitude.
In these cases, the following equation is more useful:

.. math::
    \begin{array}{lcl}
    E&=&E_0~\mEx{\mathrm{i}\,\omega_0\,t}~\left(1-\frac{m}{2}\Bigl(1-\cos{\left(\omega_m
   \,t\right)}\Bigr)\right)\\
    &=&E_0~\mEx{\mathrm{i}\,\omega_0\,t}~\Bigl(1-\frac{m}{2}+\frac{m}{4}~\mEx{\mathrm{i}\, \omega_m
   \,t}+\frac{m}{4}~\mEx{-\mathrm{i}\, \omega_m\,t}\Bigr).
    \end{array}
