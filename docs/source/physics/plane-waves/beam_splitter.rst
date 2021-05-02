.. include:: /defs.hrst
.. _beamsplitter:

***********************
Mirror and beamsplitter
***********************

As from Fresnel equations, passive optical components, such as mirrors, beam splitters and lenses, can be described as flat thin layers linearly coupling with the incident light. When light impinges on that surface, both reflection and refraction of the light may occur. A coupling coefficient is the ratio of the reflected, or transmitted, light to the incident light. These ratios are generally complex, describing not only the relative amplitudes but also the phase shifts at the interface.

We define a mirror as the contact plane between two media. We derive the coupling coefficients under normal incidence. To do that, we calculate the phase jump for the transmitted and reflected beam. Finally, we obtain the phase for the transmitted beam as a function pf the position of the mirror.
We repeat this study for a beam splitter, which is similar to a mirror except for an inclination angle.



Mirror
######

The coupling of light field amplitudes with a mirror under normal incidence can be described as follows: there are two coherent input fields, :math:`a_{1}` impinging on the mirror on the front and :math:`a_{2}` on the back surface. Two output fields leave the mirror, :math:`b_{1}` and :math:`b_{2}`.

.. _fig_flat_surface:
.. figure:: images/flat_surface.*
   :align: center

   Schematic for two coherent beams falling on the front and back surface of a mirror, :math:`a_{1}` and :math:`a_{2}`,  along with the outcoming beams reflected off either surface, :math:`b_{1}` and :math:`b_{2}`.

The following linear equations can be used to describe the coupling:

.. math::
    \begin{pmatrix}
        b_{1}\\
        b_{2}
    \end{pmatrix}
    =
    \begin{pmatrix}
        M_{11} & M_{12}\\
        M_{21} & M_{22}
    \end{pmatrix}
    \begin{pmatrix}
        a_{1} \\
        a_{2}
    \end{pmatrix}

Where :math:`M_{ij}` is a coupling coefficent. We define te coupling coefficients as:

.. math::
    M_{11} = r e^{i\rho_{1}}\\
    M_{22} = r e^{i\rho_{2}}\\
    M_{12} = M_{21} = t e^{i\tau}

where :math:`r` is the amplitude reflectance of the mirror, :math:`t` the mirror transmittance, :math:`\rho_{1}`, :math:`\rho_{2}` and :math:`\tau` are constant phase jumps for a beam reflected off the front surfece, reflected off the back surface and transmitted through the mirror, respectively. We assume  :math:`\tau` to be the same both for :math:`M_{12}` and :math:`M_{21}` not to introduce a preferred direction of propagation. 

Phase jumps at the surface
**************************

For a loss-less surface we can compute conditions for :math:`\rho` and :math:`\tau` from energy conservation:

.. math::
    |b_1|^{2} + |b_2|^{2} = a_1^{2} + a_2^{2}

each term in the equation above is defined as:

.. math::
    |b_{1}|^{2} = r^{2} a_{1}^{2} + t^{2} a_{2}^{2} + 2rt\, a_{1} a_{2}\,
    \cos(\tau-\rho_{1})\\

    |b_{2}|^{2} = t^{2} a_{1}^{2} + r^{2} a_{2}^{2} + 2rt\, a_{1} a_{2}\,
    \cos(\tau-\rho_{2})

Energy conservation requires:

.. math::
    \cos(\tau-\rho_{1}) = -\cos(\tau-\rho_{2})

which in turn requires:

.. math::
    \tau-\rho_{1} = (2N+1)\pi - (\tau-\rho_{2})

where :math:`N` is an integer. After some simple algebraic steps, we obtain:

.. math::
    \tau = (2N+1)\frac{\pi}{2} + \frac{(\rho_{1}+\rho_{2})}{2}

We arbitrarily set :math:`\rho_{1}=\rho_{2}=0` and :math:`N=0` and we will follow this convention throughout this modelling. Thus:

.. math::
    \tau =\frac{\pi}{2}

which is the total phase gain for a beam transmitted by the surface.

Tuning
******

The *tuning* :math:`\phi_{0}` gives the change in the mirror position expressed in radiants (with respect to the reference plane). A tuning of :math:`\phi_{0}=2\pi` translates the mirror by one vacuum wavelength (default wavelength set in |Finesse|): :math:`x=\lambda_{0}`. The direction of the change is defined to be in the direction of the normal vector on the front surface.

With the mirror position given in meters :math:`x`, then the corresponding tuning computes as follows:

.. math::
    \phi_{0} = k_{0} x = \frac{2\pi}{\lambda_{0}} x = \frac{\omega_{0}}{c} x

A certain displacement results in different changes in the optical path for light fields with different frequencies. In order to take that into account, :math:`\phi` can be generalised as follows:

.. math::
    \phi = \phi_{0} \frac{\omega}{\omega_{0}}

.. _fig_flat_surface_tuning:
.. figure:: images/flat_surface_tuning.*
   :align: center

   Tuning of a mirror under normal incidence. The solid line is the reference untuned mirror, the dashed one is tuned mirror.

To account for the effect of tuning, we re-define the coupling coefficients as:

.. math::
    M_{11} = r e^{2in_{1}\phi}\\
    M_{22} = r e^{-2in_{2}\phi}\\
    M_{12} = M_{21} = te^{i(\tau+\varphi)}


.. With the change of the optical path for the transmitted beam :math:`\varphi` given as:

.. .. math::
..     \varphi = (n_{1}-n_{2})\phi

where :math:`\varphi` is the chenge in the optical path for a beam transmitted through the mirror, :math:`n_{1}` and :math:`n_{2}` are the indices of refraction of the media on either side of the surface.
As was done in the previous section, we compute the conditions for :math:`\tau` from energy conservation:

.. math::
    |b_1|^{2} + |b_2|^{2} = a_1^{2} + a_2^{2}

each term in the equation above is defined as:

.. math::
    |b_{1}|^{2} = r^{2} a_{1}^{2} + t^{2} a_{2}^{2} + 2rt\, a_{1} a_{2}\,
    \cos(\tau-\rho_{1}-2n_{1}\phi+\varphi)\\

    |b_{2}|^{2} = t^{2} a_{1}^{2} + r^{2} a_{2}^{2} + 2rt\, a_{1} a_{2}\,
    \cos(\tau-\rho_{2}+2n_{2}\phi+\varphi)


Conservation of energy requires:

.. math::
    \cos(\tau-\rho_{1}-2n_{1}\phi+\varphi) =
    -\cos(\tau-\rho_{2}+2n_{2}\phi+\varphi)

Which in turn requires:

.. math::
    \tau-2n_{1}\phi+\varphi = \pi - (\tau+2n_{2}\phi+\varphi)

After some simple algebraic steps, we obtain:

.. math::
    \tau = \frac{\pi}{2} -\varphi + (n_{1}-n_{2})\phi

.. Substituting :math:`\varphi` in the equation above we obtain:

.. .. math:: 
..     \tau = \frac{\pi}{2}

Therefore, the total phase gain for a beam transmitted by a mirror in the case of tuning is given by:

.. math::
    \arg(M_{12}) = \arg(M_{21}) = \frac{\pi}{2}+(n_{1}-n_{2})\phi

which is a function of tuning.

Beam splitter
#############

A beam splitter is similar to a mirror except for the extra parameter :math:`\alpha` which indicates the tilt angle relative to the incoming beams.

Reflection
**********

.. _fig_flat_surface_tilted_Refl:
.. figure:: images/flat_surface_tilted_Refl.*
   :align: center

   Schematic for the beam reflected off a beam splitter in the reference (solid lines) and tuned case (dashed lines).

Referring to the figure above, we define the following geometrical paths as:

.. math::
    a = \frac{x}{\cos(\alpha)}\\[10pt]
    
    b = a\cos(2\alpha)\\[10pt]

    c = \frac{x}{\cos(\beta)}\\[10pt]

    d = c\cos(2\beta)\\[10pt]

where :math:`\beta` is the refraction angle given by the Snell's law:

.. math::
    n_{1}\sin(\alpha) = n_{2}\sin(\beta)

The change in the optical path due to tuning for a beam reflected on one side of a beam splitter is:

.. math::
    \left(\frac{\omega}{\omega_{0}}k_{0}\right)\, n_{1}|a + b| = 2 n_{1}\phi \cos{\alpha}\\[10pt]

As for a beam reflected on the other side, the change in the optical path is:

.. math::

    \left(\frac{\omega}{\omega_{0}}k_{0}\right)\, n_{2}|c + d| = 2 n_{2}\phi \cos{\beta}\\[10pt]

.. Transmission
.. ************

.. .. _fig_flat_surface_tilted_TrasLeft2Right:
.. .. figure:: images/flat_surface_tilted_TrasLeft2Right.*
..    :align: center

..    Schematic for the beams transmitted through a beam splitter in the reference (solid lines) and tuned case (dashed lines).

.. Referring to the figure above, we define the geometrical path for a transmitted beam in the tuned and reference case respectively as:

.. .. math::
..     b = \frac{x}{\cos(\alpha)}\\[10pt]

..     a = b\cos(\alpha-\beta) = \frac{x}{\cos(\alpha)}\cos(\alpha-\beta)

.. The change in the optical path for a beam transmitted by the beam splitter is:

.. .. math::
..      \varphi = \left(\frac{\omega}{\omega_{0}}k_{0}\right)\, [n_{1}b - n_{2}a] = \frac{\phi}{\cos(\alpha)}[n_{1}-n_{2}\cos(\alpha-\beta)]

.. where :math:`\beta` is the refraction angle given by the Snell's law:

.. .. math::
..     n_{1}\sin(\alpha) = n_{2}\sin(\beta)

**********

We define the coupling coefficients for a beam splitter as:

.. math::
    M_{11} = r e^{2in_{1}\phi\cos{\alpha}}\\
    M_{22} = r e^{-2in_{2}\phi\cos{\beta}}\\
    M_{12} = M_{21} = te^{i(\tau+\varphi)}

Where :math:`\varphi` is the chenge in the optical path for a beam transmitted through the beamsplitter due to tuning.
In a similar way to what was done before, we derive conditions for :math:`\tau` from energy conservation:

.. math::
    |b_{1}|^{2} + |b_{2}|^{2} = a_{1}^{2} + a_{2}^{2}

each term in the equation up above is defined as:

.. math::
    |b_{1}|^{2} = r^{2}a_{1}^{2} + t^{2}a_{2}^{2} + 2rt\, a_{1}
    a_{2} \,\cos(\tau+\varphi-2n_{1}\phi\cos{\alpha})\\

    |b_{2}|^{2} = t^{2} a_{1}^{2} + r^{2} a_{2}^{2} + 2rt\, a_{1} a_{2}\,
    \cos(\tau+\varphi+2n_{2}\phi\cos{\beta})

Conservation of energy requires the following:

.. math::
    \cos(\tau+\varphi - 2n_{1}\phi\cos{\alpha}) =
    -\cos(\tau+\varphi + 2n_{2}\phi\cos{\beta})

Therefore:

.. math::
    \tau+\varphi - 2n_{1}\phi\cos{\alpha} = \pi - (\tau+\varphi + 2n_{2}\phi\cos{\beta})

After some simple algebraic steps, we obtain:

.. math::
    \tau = \frac{\pi}{2} - \varphi + (n_{1}\cos(\alpha)-n_{2}\cos(\beta))\phi

.. Substituting in the equation above the change in the optical path for a beam transmitted through a beam splitter :math:`\phi`, we obtain:

.. .. math::
..     \tau = \frac{\pi}{2} -\frac{\phi}{\cos(\alpha)}[n_{1}-n_{2}\cos(\alpha-\beta)] + (n_{1}-n_{2})\phi\cos(\alpha)

Substituting :math:`\tau` in the argument of :math:`M_{12}` and :math:`M_{21}`, we obtain the total phase gain for a transmitted beam as:

.. math::
    \arg(M_{12}) = \arg(M_{21}) = \frac{\pi}{2} + (n_{1}\cos(\alpha)-n_{2}\cos(\beta))\phi
