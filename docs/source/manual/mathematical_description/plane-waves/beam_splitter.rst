.. include:: /defs.hrst
.. _beamsplitter:


Coupling of light field amplitudes
==================================

Passive optical components, such as mirrors, beam splitters and lenses, can be described mathematically using linear coupling of light field amplitudes.

From the definition of the component ‘space’ that always represents a macroscopic length, follows the necessity to perform microscopic propagations inside the mathematical representation of the components mirror and beam splitter.
To do that, we start off modelling the coupling of light field amplitudes at a simple flat surface.

-----------------------------------
Flat surface under normal incidence
-----------------------------------

We define the surface of a mirror as the contact plane between two materials of different densities.

The coupling of light field amplitudes at a simple flat surface under normal incidence can be described as follows: there are two coherent input fields, :math:`\textnormal{a}_{1}` impinging on the surface on the front and :math:`\textnormal{a}_{2}` on the back. Two output fields leave the mirror, :math:`\textnormal{b}_{1}` and :math:`\textnormal{b}_{2}`.

.. _fig_flat_surface_tuning:
.. figure:: images/flat_surface_tuning.*
   :align: center

   Tuning of a flat surface under normal incidence. The solid line is the reference plane, the dashed one is the tuned plane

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

where :math:`r` is the amplitude reflectance of the mirror, :math:`\rho_{1}` a constant phase jump due to reflection, :math:`n_{1}` the refractive index of the medium and :math:`\phi=kx`. If the surface is not located at the reference plane (:math:`x = 0`), the phase shift acquired by the propagation towards and back from the mirror is :math:`2n_{1}\phi`.

The *tuning* :math:`\phi_{0}` gives the change in the surface position expressed in radiants (with respect to the reference plane). A tuning of :math:`\phi_{0}=2\pi` translates the surface by one carrier wavelength: :math:`x=\lambda_{0}`. The direction of the change is arbitrarily defined to be in the direction of the normal vector on the front surface.


If the tuning of the surface is given in meters :math:`x`, then the corresponding tuning computes as follows:

.. math::
    \phi_{0} = k_{0} x = \frac{2\pi}{\lambda_{0}} x = \frac{\omega_{0}}{c} x

A certain displacement results in different changes in the optical path for light fields with different frequencies. In order to take that into account, :math:`\phi` can be generalised as follows:

.. math::
    \phi = \phi_{0} \frac{\omega}{\omega_{0}}

If a second light beam impinges the mirror from the other direction, its phase and amplitude change as:

.. math::
    r e^{i(\rho_{2}-2n_{2}\phi)} \textnormal{a}_{2} = M_{22} \textnormal{a}_{2}


At the surface, two materials of different densities are in contact and different phase jumps in reflection are permitted, :math:`\rho_{1}` and :math:`\rho_{2}`.
The tuning of the surface represents a change in the optical path for a beam transmitted by the surface. The phase and amplitude of that beam change as:

.. math::
    t e^{i(\tau+(n_{1}-n_{2})\phi)} \textnormal{a} = M_{12} \textnormal{a} = M_{21} \textnormal{a}

We assume that the phase jumps in transmission :math:`\tau` does not depend on the direction of propagation.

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
    \pi/2+(n_{1}-n_{2})\phi = \pi/2+(n_{1}-n_{2}) \phi_{0} \frac{\omega}{\omega_{0}}


-------------------------------
Flat surface under a tilt angle
-------------------------------

A beam splitter is similar to a mirror except for the extra parameter :math:`\alpha` which indicates the tilt angle relative to the incoming beams and that it can be connected to four nodes. To model a beam splitter, we first derive the coupling coefficients of light field amplitudes at a flat surface under an angle of inclination :math:`\alpha`.
To account for the inclination, we further generalise :math:`\phi` as:

.. math::
    \phi = \phi_{0} \frac{\omega}{\omega_{0}} \textnormal{cos}(\alpha)

.. _fig_flat_surface_tilted_tuning:
.. figure:: images/flat_surface_tilted_tuning.*
   :align: center

   Tuning of a flat surface tilted of :math:`\alpha` relative to the incoming beams. The solid line is the reference plane, the dashed one is the tuned plane

The coupling matrix has the following form:

.. math::
    \begin{pmatrix}
        \textnormal{b}_{1}\\
        \textnormal{b}_{2}\\
        \textnormal{b}_{3}\\
        \textnormal{b}_{4}
    \end{pmatrix}
    =
    \begin{pmatrix}
            0    & B_{11}  & B_{12}  &    0   \\
          B_{21} &    0    &    0    &  B_{24} \\
          B_{31} &    0    &    0    &  B_{34} \\
            0    &  B_{41} &  B_{42} &    0   
    \end{pmatrix}
    \begin{pmatrix}
        \textnormal{a}_{1}\\
        \textnormal{a}_{2}\\
        \textnormal{a}_{3} \\
        \textnormal{a}_{4}
    \end{pmatrix}

with the coefficients given as:

.. math::
    B_{12} = B_{21} =re^{i(\rho_{1}+2n_{1}\phi)}\\

    B_{43} = B_{34} = re^{i(\rho_{2}-2n_{2}\phi)}\\

    B_{31} = B_{13} = B_{42} = B_{24} = te^{i(\tau+(n_{1}-n_{2})\phi)}\\

By applying conservation of energy to :math:`\textnormal{a}_{1}` and :math:`\textnormal{a}_{3}`:

.. math::
    |\textnormal{b}_{1}|^{2} + |\textnormal{b}_{3}|^{2} = \textnormal{a}_{1}^{2} + \textnormal{a}_{3}^{2}

Along the same line of the previous section, the total phase jump in transmission is:

.. math::
    \pi/2+(n_{1}-n_{2})\phi = \pi/2+(n_{1}-n_{2}) \phi_{0} \frac{\omega}{\omega_{0}} \textnormal{cos}(\alpha)
