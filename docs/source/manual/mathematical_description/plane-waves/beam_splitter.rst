==================================
Coupling of light field amplitudes
==================================

Passive optical components, such as mirrors, beam splitters and lenses, can be described mathematically using linear coupling of light field amplitudes.

------
Mirror
------

We define a surface of the mirror as the contact plane between two materials of different densities, whose refractive indices are :math:`n_{1}` and :math:`n_{2}` -- we assume :math:`n_{2}>n_{1}`. 

.. todo:: Where is this needed? We could in principle be submerged in a high-index material and then hit a low-index glass mirror. Would that change anything?

The coupling of light field amplitudes at a simple flat mirror under normal incidence can be described as follows: there are two coherent input fields, :math:`\textnormal{In}_{1}` impinging on the mirror on the front surface and :math:`\textnormal{In}_{2}` on the back surface. Two output fields leave the mirror, :math:`\textnormal{Out}_{1}` and :math:`\textnormal{Out}_{2}`, With the amplitude coefficients for reflectance :math:`r` and transmittance :math:`t` the following equations can be composed 

.. todo:: Need to add an image here

.. todo:: It would be good to use a better notation than the old manual. I.e. fields could be
    :math:`a_1, b_1` and coupling matrices with capital letters e.g. 

    .. math::
        \begin{pmatrix}
            \textnormal{b}_{1}\\
            \textnormal{b}_{2}
        \end{pmatrix}
        = M
        \begin{pmatrix}
            \textnormal{a}_{1} \\
            \textnormal{a}_{2}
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


.. math::
    \textnormal{Out}_{1} = r \textnormal{In}_{1}e^{i\rho_{1}} + t \textnormal{In}_{2} e^{i\tau}\\

    \textnormal{Out}_{2} = r \textnormal{In}_{1}e^{i\tau} + t \textnormal{In}_{2} e^{i\rho_{2}}

At the mirror surface, two materials of different densities are in contact and different phase jumps in reflection are permitted, :math:`\rho_{1}` and :math:`\rho_{2}`. Whereas, we assume that the phase jumps in transmission :math:`\tau` does not depend on the direction of propagation.
Possible loss is included in this description because the sum :math:`r^{2}+t^{2}` may be less than one.

From the definition of the component ‘space’ that always represents a macroscopic length, follows the necessity to perform microscopic propagations inside the mathematical representation of the components mirror and beam splitter. In this description the component mirror is always hit at normal incidence. Arbitrary angles of incidence are discussed for the component beam splitter, see below.

A light field :math:`E_{in}` reflected by one side of a mirror is in general changed in phase and amplitude:

.. math::
    E_{refl1} = r e^{i(\rho_{1}+2n_{2}\phi)} E_{in1}

where :math:`r` is the amplitude reflectance of the mirror, :math:`\phi = 2kx` the phase shift acquired by the propagation towards and back from the mirror if the mirror surface is not located at the reference plane (:math:`x = 0`), :math:`n_{2}` is the refractive index of the glass of the mirror and :math:`\rho_{1}` the phase jump due to reflection.

The *tuning* :math:`\phi` gives the change in the position of mirror surface width expressed in radian (with respect to the reference plane). A tuning of :math:`\phi=2\pi` moves the mirror surface by one carrier wavelength: :math:`x=\lambda_{0}`. The direction of the change is arbitrarily defined to be in the direction of the normal vector on the front surface, i.e. a positive tuning moves the mirror from node2 towards node1.

If the change of the mirror surface position :math:`x` is given in meters, then the corresponding tuning :math:`phi` computes as follows:

.. math::
    \phi = k x = \frac{2\pi}{\lambda_{0}} x = \frac{\omega_{0}}{c} x

A certain displacement results in different phase shifts for light fields with different frequencies. The phase shift a general field acquires at the reflection on the front surface of the mirror can be written as:

.. math::
    \varphi = 2 n_{2} \phi \frac{\omega}{\omega_{0}}

If a second light beam :math:`E_{in2}` impinges the mirror from the other direction, its phase and amplitude change as:

.. math::
    E_{refl2} = r e^{i(\rho_{2}-2n_{2}\phi)} E_{in2}

The tuning of a mirror represents a change in the optical path. The phase and amplitude of a beam transmitted by the mirror change as:

.. math::
    E_{trans} = t e^{i(\tau+(n_{2}-n_{1})\phi)} E_{in2}

The coupling matrix for a mirror is:
\

.. math::
    \begin{pmatrix}
        \textnormal{Out}_{1}\\
        \textnormal{Out}_{2}
    \end{pmatrix}
    =
    \begin{pmatrix}
        m_{11} & m_{12}\\
        m_{21} & m_{22}
    \end{pmatrix}
    \begin{pmatrix}
        \textnormal{In}_{1} \\
        \textnormal{In}_{2}
    \end{pmatrix}

with the coefficients given as:

.. math::
    m_{11} = re^{i(\rho_{1}+2n_{2}\phi)}\\

    m_{22} = re^{i(\rho_{2}-2n_{2}\phi)}\\

    m_{12} = m_{21} = te^{i(\tau+(n_{2}-n_{1})\phi)}

As energy must be confirmed:

.. math::
    |\textnormal{Out}_{1}|^{2} + |\textnormal{Out}_{2}|^{2} = |\textnormal{In}_{1}|^{2} + |\textnormal{In}_{2}|^{2}

Therefore we must have:

.. math::
    (\rho_{1}+\rho_{2})-2\tau = (2N+1)\pi + 2(n_{2}-n_{1})\phi

We arbitrarily set :math:`\rho=\rho_{1}=\rho_{2}` and :math:`N=0` so that:

.. math::
    \rho-\tau = \frac{\pi}{2} + (n_{2}-n_{1})\phi


.. todo:: Need to add a conclusion of what this means and how it is implemented. I.e. we set rho=0 and this leads to the tau=i+(n2-n1)\phi.


-------------
Beam splitter
-------------
A beam splitter is similar to a mirror except for the extra parameter :math:`\alpha` which indicates the angle of incidence of the incoming beams and that it can be connected to four nodes. As in the section above, tuning the beam lengthens (or contracts) the beam splitter in the direction perpendicular to the reference surface.
Simple geometric calculations lead to the following equation for the optical phase change:

.. math::
    \varphi = 2 n_{2} \phi \frac{\omega}{\omega_{0}} \textnormal{cos}(\alpha)

The coupling matrix has the following form:

.. math::
    \begin{pmatrix}
        \textnormal{Out}_{1}\\
        \textnormal{Out}_{2}\\
        \textnormal{Out}_{3}\\
        \textnormal{Out}_{4}
    \end{pmatrix}
    =
    \begin{pmatrix}
            0    & bs_{11} & bs_{12} &    0   \\
        bs_{21} &    0    &    0    & bs_{24} \\
        bs_{31} &    0    &    0    & bs_{34} \\
            0    & bs_{41} & bs_{42} &    0   
    \end{pmatrix}
    \begin{pmatrix}
        \textnormal{In}_{1}\\
        \textnormal{In}_{2}\\
        \textnormal{In}_{3} \\
        \textnormal{In}_{4}
    \end{pmatrix}

with the coefficients given as:

.. math::
    bs_{12} = bs_{21} =re^{i(\rho_{1}+2n_{2}\phi\textnormal{cos}(\alpha))}\\

    bs_{43} = bs_{34} = re^{i(\rho_{2}-2n_{2}\phi\textnormal{cos}(\alpha))}\\

    bs_{31} = bs_{13} = te^{i(\tau+(n_{2}-n_{1})\phi\textnormal{cos}(\alpha))}\\

    bs_{42} = bs_{24} = te^{i(\tau+(n_{2}-n_{1})\phi\textnormal{cos}(\alpha))}

By applying conservation of energy to :math:`\textnormal{In}_{1}` and :math:`\textnormal{In}_{2}`:

.. math::
    |\textnormal{Out}_{1}|^{2} + |\textnormal{Out}_{3}|^{2} = |\textnormal{In}_{1}|^{2} + |\textnormal{In}_{3}|^{2}

we obstain:

.. math::
    (\rho_{1}+\rho_{2})-2\tau = (2N+1)\pi + 2(n_{2}-n_{1})\phi\textnormal{cos}(\alpha)

We arbitrarily set :math:`\rho=\rho_{1}=\rho_{2}` and :math:`N=0` so that:

.. math::
    \rho-\tau = \frac{\pi}{2} + (n_{2}-n_{1})\phi\textnormal{cos}(\alpha)