.. include:: /defs.hrst
.. _beamsplitter:


Coupling of light field amplitudes
==================================

Passive optical components, such as mirrors, beam splitters and lenses, can be described mathematically using linear coupling of light field amplitudes.

From the definition of the component ‘space’ that always represents a macroscopic length, follows the necessity to perform microscopic propagations inside the mathematical representation of the components mirror and beam splitter.


------
Mirror
------

The coupling of light field amplitudes with a mirror under normal incidence can be described as follows: there are two coherent input fields, :math:`\textnormal{a}_{1}` impinging on the mirror on the front and :math:`\textnormal{a}_{2}` on the back surface. Two output fields leave the mirror, :math:`\textnormal{b}_{1}` and :math:`\textnormal{b}_{2}`.

.. _fig_flat_surface_tuning:
.. figure:: images/flat_surface_tuning.*
   :align: center

   Tuning of a mirror under normal incidence. The solid line is the reference untuned mirror, the dashed one is the mirror after tuning.

The following linear equations can be used to describe the coupling:

.. math::
    \begin{pmatrix}
        \textnormal{b}_{1}\\
        \textnormal{b}_{2}
    \end{pmatrix}
    =
    \begin{pmatrix}
        M_{11} & M_{12}\\
        M_{21} & M_{22}
    \end{pmatrix}
    \begin{pmatrix}
        \textnormal{a}_{1} \\
        \textnormal{a}_{2}
    \end{pmatrix}

Where :math:`M_{ij}` is a coupling coefficent.
A light field reflected by one side of a mirror is in general changed in phase and amplitude:

.. math::
    r e^{i(\rho_{1}+2n_{1}\phi)} \textnormal{a}_{1} = M_{11} a_{1}

where :math:`r` is the amplitude reflectance of the mirror, :math:`\rho_{1}` a constant phase jump due to reflection, :math:`n_{1}` the refractive index of the medium and :math:`\phi=kx`. If the mirror is not located at the reference plane (:math:`x = 0`), the phase shift acquired by the propagation towards and back from the mirror is :math:`2n_{1}\phi`.

The *tuning* :math:`\phi_{0}` gives the change in the mirror position expressed in radiants (with respect to the reference plane). A tuning of :math:`\phi_{0}=2\pi` translates the mirror by one carrier wavelength: :math:`x=\lambda_{0}`. The direction of the change is arbitrarily defined to be in the direction of the normal vector on the front surface.


If the tuning of the mirror is given in meters :math:`x`, then the corresponding tuning computes as follows:

.. math::
    \phi_{0} = k_{0} x = \frac{2\pi}{\lambda_{0}} x = \frac{\omega_{0}}{c} x

A certain displacement results in different changes in the optical path for light fields with different frequencies. In order to take that into account, :math:`\phi` can be generalised as follows:

.. math::
    \phi = \phi_{0} \frac{\omega}{\omega_{0}}

If a second light beam impinges the mirror from the other direction, its phase and amplitude change as:

.. math::
    r e^{i(\rho_{2}-2n_{2}\phi)} \textnormal{a}_{2} = M_{22} \textnormal{a}_{2}


At the surface, two materials of different densities are in contact and different phase jumps in reflection are permitted, :math:`\rho_{1}` and :math:`\rho_{2}`.
The tuning of the mirror represents a change in the optical path for a beam transmitted by the mirror. The phase and amplitude of that beam change as:

.. math::
    t e^{i(\tau+(n_{1}-n_{2})\phi)} \textnormal{a} = M_{12} \textnormal{a} = M_{21} \textnormal{a}

where :math:`t` is the mirror transmittance. We assume that the phase jumps in transmission :math:`\tau` does not depend on the direction of propagation.

To summarise, the coupling coefficients are given as:

.. math::
    M_{11} = re^{i(\rho_{1}+2n_{1}\phi)}\\

    M_{22} = re^{i(\rho_{2}-2n_{2}\phi)}\\

    M_{12} = M_{21} = te^{i(\tau+(n_{1}-n_{2})\phi)}

As energy must be conserved:

.. math::
    |\textnormal{b}_{1}|^{2} + |\textnormal{b}_{2}|^{2} = \textnormal{a}_{1}^{2} + \textnormal{a}_{2}^{2}

each term in the equation up above is a power and is defined as:

.. math::
    |\textnormal{b}_{1}|^{2} = r^{2}\textnormal{a}_{1}^{2} + t^{2}\textnormal{a}_{2}^{2} + 2rt\textnormal{a}_{1}\textnormal{a}_{2}\textnormal{cos}(\tau-\rho_{1}-2n_{1}\phi+(n_{1}-n_{2})\phi)\\

    |\textnormal{b}_{2}|^{2} = t^{2}\textnormal{a}_{1}^{2} + r^{2}\textnormal{a}_{2}^{2} + 2rt\textnormal{a}_{1}\textnormal{a}_{2}\textnormal{cos}(\tau-\rho_{2}+2n_{2}\phi+(n_{1}-n_{2})\phi)

Conservation of energy requires the following:

.. math::
    \textnormal{cos}(\tau-\rho_{1}-2n_{1}\phi+(n_{1}-n_{2})\phi) = -\textnormal{cos}(\tau-\rho_{2}+2n_{2}\phi+(n_{1}-n_{2})\phi)

Therefore:

.. math::
    2\tau - (\rho_{1}+\rho_{2}) = (2N+1)\pi 


Where :math:`N` is an integer. We arbitrarily set :math:`\rho_{1}=\rho_{2}=0` and :math:`N=0` so that:

.. math::
    \tau = \frac{\pi}{2}

By substituting :math:`\tau` into the equation for the coupling coefficients :math:`M_{12}=M_{21}` we obtain:

.. math::
    M_{12} = M_{21} = te^{i(\pi/2+(n_{1}-n_{2})\phi)}

Thus, the total phase jump in transmission is:

.. math::
    \textnormal{arg}(M_{12}) = \textnormal{arg}(M_{21}) = \pi/2+(n_{1}-n_{2})\phi = \pi/2+(n_{1}-n_{2}) \phi_{0} \frac{\omega}{\omega_{0}}


-------------
Beam splitter
-------------

A beam splitter is similar to a mirror except for the extra parameter :math:`\alpha` which indicates the tilt angle relative to the incoming beams and that it can be connected to four nodes.
To account for the inclination, we further generalise :math:`\phi` as:

.. math::
    \phi = \phi_{0} \frac{\omega}{\omega_{0}} \textnormal{cos}(\alpha)

.. _fig_flat_surface_tilted_tuning:
.. figure:: images/flat_surface_tilted_tuning.*
   :align: center

   Tuning of a mirror tilted of :math:`\alpha` relative to the incoming beams. The solid line is the untuned mirror, the dashed one is the mirror after tuning.

As in the previous section, we consider two coherent beams impinging on either side of a beam splitter, :math:`a_{1}` and :math:`a_{2}`.

.. math::
    \begin{pmatrix}
        \textnormal{b}_{1}\\
        \textnormal{b}_{2}
    \end{pmatrix}
    =
    \begin{pmatrix}
        B_{11} & B_{12}\\
        B_{21} & B_{22}
    \end{pmatrix}
    \begin{pmatrix}
        \textnormal{a}_{1} \\
        \textnormal{a}_{2}
    \end{pmatrix}

where :math:`B_{ij}` is a coupling coefficent, :math:`b_{1}` and :math:`b_{2}` the outcoming fields leaving the beam splitter. Simple geometric considerations lead to the following definitions:

.. math::
    \varphi = \frac{\phi}{\textnormal{cos}(\alpha-\beta)}\\

    \varphi' = \frac{\phi}{\textnormal{cos}(\alpha-\beta')}

where :math:`\beta` and :math:`\beta'` are defined by the equations:

.. math::
    n_{1}\textnormal{sin}(\alpha) = n_{2}\textnormal{sin}(\beta)\\

    n_{1}\textnormal{sin}(\beta') = n_{2}\textnormal{sin}(\alpha)\\

Along the same line of the previous section, we define :math:`B_{11}` and :math:`B_{22}` as:

.. math::
    B_{11} = re^{i(\rho_{1}+2n_{1}\phi)}\\

    B_{22} = re^{i(\rho_{2}-2n_{2}\phi)}\\


A light field transmitted by the front to back side of the beam splitter is changed in phase and amplitude:

.. math::
    t e^{i(\tau+n_{1}\phi-n_{2}\varphi)} \textnormal{a} = B_{21} \textnormal{a}

If a second light beam impinges the mirror from the other direction, its phase and amplitude change as:

.. math::
    t e^{i(\tau+n_{1}\varphi'-n_{2}\phi)} \textnormal{a} = B_{12} \textnormal{a}

So, :math:`B_{21}` and :math:`B_{12}` are defined as:

.. math::
    B_{21} = t e^{i(\tau+n_{1}\phi-n_{2}\varphi)}\\

    B_{12} = e^{i(\tau+n_{1}\varphi'-n_{2}\phi)}

As energy must be conserved:

.. math::
    |\textnormal{b}_{1}|^{2} + |\textnormal{b}_{2}|^{2} = \textnormal{a}_{1}^{2} + \textnormal{a}_{2}^{2}

each term in the equation up above is defined as:

.. math::
    |\textnormal{b}_{1}|^{2} = r^{2}\textnormal{a}_{1}^{2} + t^{2}\textnormal{a}_{2}^{2} + 2rt\textnormal{a}_{1}\textnormal{a}_{2}\textnormal{cos}(\tau-\rho_{1}-2n_{1}\phi+n_{1}\varphi'-n_{2}\phi)\\

    |\textnormal{b}_{2}|^{2} = t^{2}\textnormal{a}_{1}^{2} + r^{2}\textnormal{a}_{2}^{2} + 2rt\textnormal{a}_{1}\textnormal{a}_{2}\textnormal{cos}(\tau-\rho_{2}+2n_{2}\phi+n_{1}\phi-n_{2}\varphi)

Conservation of energy requires the following:

.. math::
    \textnormal{cos}(\tau-\rho_{1}-2n_{1}\phi+n_{1}\varphi'-n_{2}\phi) = -\textnormal{cos}(\tau-\rho_{2}+2n_{2}\phi+n_{1}\phi-n_{2}\varphi)

Therefore:

.. math::
    2\tau - (\rho_{1}+\rho_{2}) = (2N+1)\pi + (n_{1}-n_{2})\phi - n_{1}\varphi' + n_{2}\varphi

We arbitrarily set :math:`\rho_{1}=\rho_{2}=0` and :math:`N=0` so that:

.. math::
    \tau = \frac{1}{2}[\pi + (n_{1}-n_{2})\phi - n_{1}\varphi' + n_{2}\varphi]

By substituting :math:`\tau` into the equation for :math:`B_{21}` and :math:`B_{12}`, we obtain the total phase jump in transmission as:

.. math::
        
    \textnormal{arg}(B_{21}) = \frac{1}{2}\left[\pi+\left(3-\frac{1}{\textnormal{cos}(\alpha-\beta')}\right)n_{1}\phi-\left(1+\frac{1}{\textnormal{cos}(\alpha-\beta)}\right)n_{2}\phi\right]\\

    \textnormal{arg}(B_{12}) = \frac{1}{2}\left[\pi+\left(1+\frac{1}{\textnormal{cos}(\alpha-\beta')}\right)n_{1}\phi-\left(3-\frac{1}{\textnormal{cos}(\alpha-\beta)}\right)n_{2}\phi\right]
