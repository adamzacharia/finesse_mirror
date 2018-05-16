.. _multiple_frequencies:

Light with Multiple Frequency Components
========================================

.. math::
    \renewcommand{\I}{{\mathrm{i}\,}}
    \renewcommand{\myRe}[1]{{{\Re}\left\{ #1 \right\} }}
    \renewcommand{\myIm}[1]{{{\Im}\left\{{#1}\right\}}}
    \renewcommand{\mEx}[1]{\exp{\left(#1\right)}}
    \renewcommand{\mExB}[1]{\exp{\Bigl(#1\Bigr)}}
    \renewcommand{\mCosB}[1]{\cos{\Bigl(#1\Bigr)}}
    \renewcommand{\mCos}[1]{\cos{\left(#1\right)}}
    \renewcommand{\mSin}[1]{\sin{\left(#1\right)}}
    \renewcommand{\HG}{Hermite--Gauss\xspace}
    \renewcommand{\zr}{{z_{\mathrm{R}}}}
    \renewcommand{\w}{\omega}
    \renewcommand{\T}{{\,t}}
    \renewcommand{\WT}[1]{{\widetilde{#1}}}
    \renewcommand{\gw}{gravitational wave\xspace}
    \renewcommand{\Tun}{ \phi}
    \newcommand{\sollgleich}{{\stackrel{!}{=}}}
    \renewcommand{\roc}{{R_{\mathrm{C}}}}
    \renewcommand{\M}[1]{{{\mathrm{TEM}}_{#1}}}
    \renewcommand{\SSm}[1]{\scriptscriptstyle\mathrm{#1}}
    \newcommand{\OmMod}{{\Omega}}
    \renewcommand{\Finesse}{\textsc{Finesse}\xspace}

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


Modulation of light fields
==========================
    
Laser interferometers typically use three different types of light
fields: the laser with a frequency of, for example,
:math:`f\approx2.8\cdot10^{14}\mathrm{\ Hz}`, *radio frequency* (RF)
sidebands used for interferometer control with frequencies (offset to
the laser frequency) of :math:`f\approx1\cdot10^{6}` to
:math:`150\cdot10^{6}\mathrm{\ Hz}`, and the *signal* sidebands at
frequencies of 1 to 10,000~Hz [#f1]_. As these modulations usually have as their
origin a change in optical path length, they are often phase modulations of
the laser frequency, the RF sidebands are utilised for optical readout
purposes, while the signal sidebands carry the signal to be measured
(the gravitational-wave signal plus noise created in the interferometer).

The figure in the previous section shows a *time domain* representation of an
electromagnetic wave of frequency :math:`\omega_0`, whose amplitude or phase is
modulated at a frequency :math:`\Omega`. One can easily see some
characteristics of these two types of modulation, for example, that amplitude
modulation leaves the zero crossing of the wave unchanged whereas with phase
modulation the maximum and minimum amplitude of the wave remains the same.  In
the *frequency domain* in which a modulated field is expanded into several
unmodulated field components, the interpretation of modulation becomes even
easier: any sinusoidal modulation of amplitude or phase generates new field
components, which are shifted in frequency with respect to the initial field.
Basically, light power is shifted from one frequency component, the *carrier*,
to several others, the *sidebands*. The relative amplitudes and phases of these
sidebands differ for different types of modulation and different modulation
strengths. This section demonstrates how to compute the sideband components for
amplitude, phase and frequency modulation.

.. rubric:: Footnotes
.. [#f1] The signal sidebands are sometimes also called *audio sidebands*
         because of their frequency range.

.. _phase_mod:

Phase Modulation
================

Phase modulation can create a large number of sidebands. The number of
sidebands with noticeable power depends on the modulation strength (or
depth) given by the *modulation index* :math:`m`. Assuming an input
field

.. math::
    E_{\mathrm{in}}=E_0~\exp{\left(\mathrm{i}\,\omega_0\,t\right)},


a sinusoidal phase modulation of the field can be described as

.. math::
    E=E_0~\exp\Bigl(\mathrm{i}\,(\omega_0\,t + m \cos{\left(\Omega\,t\right)})\Bigr).


This equation can be expanded using the identity~\cite{Gradstein8511}
Using the identity [Gradstein-Ryshik, Vol. 2, No. 8.511]

.. math::
    \exp(\mathrm{i}\, z \cos\varphi)=\sum_{k=-\infty}^\infty \mathrm{i}\,^kJ_k(z)\exp(\mathrm{i}\, k \varphi),


with *Bessel functions of the first kind* :math:`J_k(m)`. We can write

.. math::
    E=E_0~\exp{\left(\mathrm{i}\,\omega_0\,t\right)}~\sum_{k=-\infty}^{\infty}\mathrm{i}\,^{\,k}~J_k(m)~\exp{\left(\mathrm{i}\, k \Omega\,t\right)}.


The field for :math:`k=0`, oscillating with the frequency of the input field
:math:`\omega_0`, represents the carrier. The sidebands can be divided into
*upper* (:math:`k>0`) and *lower* (:math:`k<0`) sidebands. These
sidebands are light fields that have been shifted in frequency by :math:`k\,
\Omega`. The upper and lower sidebands with the same absolute value of
:math:`k` are called a pair of sidebands of order
:math:`k`. Equation~(\ref{eq:bessel0}) shows that the carrier is surrounded
by an infinite number of sidebands.  However, for small modulation
indices (:math:`m<1`) the Bessel functions rapidly decrease with increasing
:math:`k` (the lowest orders of the Bessel functions are shown in
Figure~\ref{fig:bessel_functions}). For small modulation indices we
can use the approximation~\cite{Abramowitz65}

.. math::
    J_k(m)~=\left(\frac{m}{2}\right)^k\sum_{n=0}^\infty\frac{\left(-\frac{m^2}{4}\right)^n}
    {n! (k+n)!}=\frac{1}{k!}\left(\frac{m}{2}\right)^k+O\left(m^{k+2}\right).


In which case, only a few sidebands have to be taken into account. For
:math:`m\ll1` we can write

.. math::
    \begin{array}{lcl}
    E&=&E_0~\exp{\left(\mathrm{i}\,\omega_0\,t\right)}\\
    & & \times\Bigl(J_0(m)-\mathrm{i}\, J_{-1}(m)~\exp{\left(-\mathrm{i}\, \Omega\,t\right)}+\mathrm{i}\, J_{1}(m)~\exp{\left(\mathrm{i}\,
    \Omega\,t\right)}\Bigr),
    \end{array}


and with

.. math::
    J_{-k}(m)=(-1)^kJ_k(m),


we obtain

.. math::
    E=E_0~\exp{\left(\mathrm{i}\,\omega_0\,t\right)}~\left(1+\mathrm{i}\,\frac{m}{2}\Bigl(\exp{\left(-\mathrm{i}\,
    \Omega\,t\right)}+\exp{\left(\mathrm{i}\, \Omega\,t\right)}\Bigr)\right),


as the first-order approximation in :math:`m`. In the above equation the
carrier field remains unchanged by the modulation, therefore this
approximation is not the most intuitive. It is clearer if the
approximation up to the second order in :math:`m` is given:

.. math::
    E=E_0~\exp{\left(\mathrm{i}\,\omega_0\,t\right)}~\left(1-\frac{m^2}{4}+\mathrm{i}\,\frac{m}{2}\Bigl(\exp{\left(-\mathrm{i}\,
    \Omega\,t\right)}+\exp{\left(\mathrm{i}\, \Omega\,t\right)}\Bigr)\right),


which shows that power is transferred from the carrier to the sideband fields.

Higher-order expansions in :math:`m` can be performed simply by specifying
the highest order of Bessel function, which is to be used in the sum in
Equation~(\ref{eq:bessel0}), i.e.~

.. math::
    E=E_0~\exp{\left(\mathrm{i}\,\omega_0\,t\right)}~\sum_{k=-order}^{order}i^{\,k}~J_k(m)~\exp{\left(\mathrm{i}\, k \Omega\,t\right)}.
    \label{eq:bessel1}


Frequency modulation
====================

For small modulation, indices, phase modulation and frequency
modulation can be understood as different descriptions of the same
effect~\cite{Heinzel99}. Following the same spirit as above we would
assume a modulated frequency to be given by

.. math::
    \omega=\omega_0+m'\cos{\left(\Omega\,t\right)},


and then we might be tempted to write

.. math::
    E=E_0~\mExB{\mathrm{i}\,(\omega_0 + m' \cos{\left(\Omega\,t\right)})\,t},


which would be wrong. The frequency of a wave is actually defined as
:math:`\omega/(2\pi)=f= d\varphi/dt`. Thus, to obtain the frequency given in
Equation~(\ref{eq:freqmod}), we need to have a phase of

.. math::
    \omega_0\,t + \frac{m'}{\Omega} \mSin{\Omega\,t}.


For consistency with the notation for phase modulation, we define the
modulation index to be

.. math::
    m=\frac{m'}{\Omega}=\frac{\Delta \omega}{\Omega},


with :math:`\Delta\omega` as the frequency swing -- how *far* the frequency
is shifted by the modulation -- and :math:`\Omega` the modulation frequency
-- how *fast* the frequency is shifted. Thus, a sinusoidal
frequency modulation can be written as

.. math::
    E=E_0\mEx{\mathrm{i}\,\varphi}=E_0~\mEx{\mathrm{i}\,\left(\omega_0\,t + \frac{\Delta\omega}{\Omega} \cos{\left(\Omega\,t\right)}\right)},


which is exactly the same expression as Equation~(\ref{eq:mod1}) for
phase modulation. The practical difference is the typical size of the
modulation index, with phase modulation having a modulation index of
:math:`m<10`, while for frequency modulation, typical numbers might be
:math:`m>10^4`. Thus, in the case of frequency modulation, the
approximations for small :math:`m` are not valid. The series expansion using
Bessel functions, as in Equation~(\ref{eq:bessel0}), can still be
performed; however, very many terms of the resulting sum need to be
taken into account.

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
    E&=&E_0~\mEx{\mathrm{i}\,\omega_0\,t}~\Bigl(1+m\cos{\left(\Omega\,t\right)}\Bigr)\\
    &=&E_0~\mEx{\mathrm{i}\,\omega_0\,t}~\Bigl(1+\frac{m}{2}~\mEx{\mathrm{i}\, \Omega
   \,t}+\frac{m}{2}~\mEx{-\mathrm{i}\, \Omega\,t}\Bigr).
    \end{array}


However, passive amplitude modulators (like acousto-optic modulators or
electro-optic modulators with polarisers) can only reduce the amplitude.
In these cases, the following equation is more useful:

.. math::
    \begin{array}{lcl}
    E&=&E_0~\mEx{\mathrm{i}\,\omega_0\,t}~\left(1-\frac{m}{2}\Bigl(1-\cos{\left(\Omega
   \,t\right)}\Bigr)\right)\\
    &=&E_0~\mEx{\mathrm{i}\,\omega_0\,t}~\Bigl(1-\frac{m}{2}+\frac{m}{4}~\mEx{\mathrm{i}\, \Omega
   \,t}+\frac{m}{4}~\mEx{-\mathrm{i}\, \Omega\,t}\Bigr).
    \end{array}

