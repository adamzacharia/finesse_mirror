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