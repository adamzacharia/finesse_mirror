==================================
Coupling of light field amplitudes
==================================

Passive optical components, such as mirrors, beam splitters and lenses, can be described mathematically using linear coupling of light field amplitudes.

------
Mirror
------

We define a surface of the mirror as the contact plane between two materials of different densities, whose refractive indices are :math:`n_{1}` and :math:`n_{2}`. 

The coupling of light field amplitudes at a simple flat mirror under normal incidence can be described as follows: there are two coherent input fields, :math:`\textnormal{a}_{1}` impinging on the mirror on the front surface and :math:`\textnormal{a}_{2}` on the back surface. Two output fields leave the mirror, :math:`\textnormal{b}_{1}` and :math:`\textnormal{b}_{2}`, With the amplitude coefficients for reflectance :math:`r` and transmittance :math:`t` the following equations can be composed 

.. todo:: Need to add an image here

.. math::
    \textnormal{b}_{1} = r \textnormal{a}_{1}e^{i\rho_{1}} + t \textnormal{a}_{2} e^{i\tau}\\

    \textnormal{b}_{2} = r \textnormal{a}_{1}e^{i\tau} + t \textnormal{a}_{2} e^{i\rho_{2}}

At the mirror surface, two materials of different densities are in contact and different phase jumps in reflection are permitted, :math:`\rho_{1}` and :math:`\rho_{2}`. Whereas, we assume that the phase jumps in transmission :math:`\tau` does not depend on the direction of propagation.
Possible loss is included in this description because the sum :math:`r^{2}+t^{2}` may be less than one.

From the definition of the component ‘space’ that always represents a macroscopic length, follows the necessity to perform microscopic propagations inside the mathematical representation of the components mirror and beam splitter. In this description the component mirror is always hit at normal incidence. Arbitrary angles of incidence are discussed for the component beam splitter, see below.

A light field reflected by one side of a mirror is in general changed in phase and amplitude:

.. math::
    E_{refl1} = r e^{i(\rho_{1}+2n_{1}\phi)} E_{in1}

where :math:`r` is the amplitude reflectance of the mirror, :math:`\phi = 2kx` the phase shift acquired by the propagation towards and back from the mirror if the mirror surface is not located at the reference plane (:math:`x = 0`), :math:`n_{1}` is the refractive index of the glass of the mirror and :math:`\rho_{1}` the phase jump due to reflection.

The *tuning* :math:`\phi` gives the change in the mirror width expressed in radian (with respect to the reference plane). A tuning of :math:`\phi=2\pi` lengthens the mirror by one carrier wavelength: :math:`x=\lambda_{0}`. The direction of the change is arbitrarily defined to be in the direction of the normal vector on the front surface, i.e. a positive tuning lengthens the mirror from node2 towards node1.

If the lengthening of the mirror is given in meters :math:`x`, then the corresponding tuning :math:`phi` computes as follows:

.. math::
    \phi = k x = \frac{2\pi}{\lambda_{0}} x = \frac{\omega_{0}}{c} x

A certain displacement results in different phase shifts for light fields with different frequencies. The phase shift a general field acquires at the reflection on the front surface of the mirror can be written as:

.. math::
    \tilde{\phi} = 2 n_{1} \phi \frac{\omega}{\omega_{0}}

If a second light beam impinges the mirror from the other direction, its phase and amplitude change as:

.. math::
    E_{refl2} = r e^{i(\rho_{2}-2n_{2}\phi)} E_{in2}

The tuning of a mirror represents a change in the optical path. The phase and amplitude of a beam transmitted by the mirror change as:

.. math::
    E_{trans} = t e^{i(\tau+(n_{1}-n_{2})\phi)} E_{in}

The coupling matrix for a mirror is:
\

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

with the coefficients given as:

.. math::
    M_{11} = re^{i(\rho_{1}+2n_{1}\phi)}\\

    M_{22} = re^{i(\rho_{2}-2n_{2}\phi)}\\

    M_{12} = M_{21} = te^{i(\tau+(n_{1}-n_{2})\phi)}

As energy must be conserved:

.. math::
    |\textnormal{b}_{1}|^{2} + |\textnormal{b}_{2}|^{2} = \textnormal{a}_{1}^{2} + \textnormal{a}_{2}^{2}

each term in the equation up above is a power and is defined as:

.. math::
    |\textnormal{b}_{1}|^{2} = r^{2}\textnormal{a}_{1}^{2} + t^{2}\textnormal{a}_{2}^{2} + 2rt\textnormal{a}_{1}\textnormal{a}_{2}\textnormal{cos}(\tau-\rho_{1}-2n_{1}\phi+(n_{1}-n_{2})\phi) 

    |\textnormal{b}_{2}|^{2} = t^{2}\textnormal{a}_{1}^{2} + r^{2}\textnormal{a}_{2}^{2} + 2rt\textnormal{a}_{1}\textnormal{a}_{2}\textnormal{cos}(\tau-\rho_{2}+2n_{2}\phi+(n_{1}-n_{2})\phi)

Conservation of energy requires the following:

.. math::
    \textnormal{cos}(\tau-\rho_{1}-2n_{1}\phi+(n_{1}-n_{2})\phi) = -\textnormal{cos}(\tau-\rho_{2}+2n_{2}\phi+(n_{1}-n_{2})\phi)

Therefore:

.. math::
    2\tau - (\rho_{1}+\rho_{2}) = (2N+1)\pi 


We arbitrarily set :math:`\rho_{1}=\rho_{2}=0` and :math:`N=0` so that:

.. math::
    \tau = \frac{\pi}{2}

If we substitute :math:`\tau` into the equation for the coupling coefficients :math:`M_{12}=M_{21}` we obtain:

.. math::
    M_{12} = M_{21} = te^{i(\pi/2+(n_{1}-n_{2})\phi)}

Thus, the total phase jump in transmission is:

.. math::
    \tilde{\tau} = \pi/2+(n_{1}-n_{2})\phi


-------------
Beam splitter
-------------
A beam splitter is similar to a mirror except for the extra parameter :math:`\alpha` which indicates the angle of incidence of the incoming beams and that it can be connected to four nodes. As in the section above, tuning the beam lengthens (or contracts) the beam splitter in the direction perpendicular to the reference surface.
Simple geometric calculations lead to the following equation for the optical phase change:

.. math::
    \tilde{\phi} = 2 n_{2} \phi \frac{\omega}{\omega_{0}} \textnormal{cos}(\alpha)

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
    B_{12} = B_{21} =re^{i(\rho_{1}+2n_{1}\phi\textnormal{cos}(\alpha))}\\

    B_{43} = B_{34} = re^{i(\rho_{2}-2n_{2}\phi\textnormal{cos}(\alpha))}\\

    B_{31} = B_{13} = B_{42} = B_{24} = te^{i(\tau+(n_{1}-n_{2})\phi\textnormal{cos}(\alpha))}\\

By applying conservation of energy to :math:`\textnormal{In}_{1}` and :math:`\textnormal{In}_{2}`:

.. math::
    |\textnormal{Out}_{1}|^{2} + |\textnormal{Out}_{3}|^{2} = |\textnormal{In}_{1}|^{2} + |\textnormal{In}_{3}|^{2}

