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