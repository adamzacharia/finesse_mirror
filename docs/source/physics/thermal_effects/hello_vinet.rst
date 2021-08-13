.. include:: /defs.hrst


Thermal lensing and deformations using Hello-Vinet
**************************************************

A small fraction of power is absorbed from a beam whenever
it transmits or reflects from a physical optical component.
This absorbed power is dumped into the optic which can heat
up. Two main effects are apparent, a thermal gradient develops
within the substrate of the optic and the optic expands
deforming and reflective surface.

Solving how such heating effects optical field usually requires finite
element analysis tools solving the thermal diffussion and
linear elastic problems for some 3D mirror. There also exists
a collection of analtic solutions for on-axis cylindrically
symmetric heating beams interacting with a cylindrical mirror.
This is colloqualy known as the Hello-Vinet equations in the
gravitational wave community, after the two authors who derived
the equations. There also exists a review article :cite:`vinet_liv_rev`
which summarises their work by Vinet.

Finesse provides some of the Hello-Vinet calculations which
can all be found in :py:mod:`finesse.cymath.hello_vinet`.

Steady state substrate temperature
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

With heat dumped into an optic, a temperature profile develops in the
substrate and gradients are formed.

.. jupyter-execute::

    import finesse
    import numpy as np
    import matplotlib.pyplot as plt
    from finesse.cymath.hello_vinet import substrate_temperatures
    from finesse.materials import FusedSilica
    finesse.init_plotting()

    a = 0.17 # mirror radius
    h = 0.2  # mirror thickness
    w = 53e-3 # spot size radius
    r = np.linspace(-a, a, 50) # radial points
    z = np.linspace(-h/2, h/2, 100) # longitudinal points
    # absorption coefficients
    epsilon_bulk = 0.5e-6 * 100 # 0.5ppm/cm -> ppm/m
    epsilon_coat = 0.4e-6
    material = FusedSilica

    T_coat_per_W, T_bulk_per_W = substrate_temperatures(
        r, z, a, h, w, material, epsilon_bulk, epsilon_coat
    )

This method will return the 2D axially symmetric temperature profile
within the optic. The returned arrays are temperature change per Watt
of optical power. Therefore to get the actual temperature changes you
must multiply the results by the incident power on the coating or the
power going through the substrate.

.. jupyter-execute::

    plt.title("Coating heating")
    plt.contourf(r, z, T_coat_per_W)
    plt.xlabel("r [m]")
    plt.ylabel("z [m]")
    plt.colorbar(label='dT/W [K]')

.. jupyter-execute::

    plt.title("Bulk heating")
    plt.contourf(r, z, T_bulk_per_W)
    plt.xlabel("r [m]")
    plt.ylabel("z [m]")
    plt.colorbar(label='dT/W [K]')

Currently the code only supports HG00 heating beams.

Steady state thermal lens
~~~~~~~~~~~~~~~~~~~~~~~~~

The effective thermal lens due to this temperature distribution in the substrate
is computed with the integral

.. math::

    \frac{dn}{dT} \int T(r,z) dz

The above :meth:`finesse.cymath.hello_vinet.substrate_temperatures` outputs can be numerically integrated, but
we can also use the :meth:`finesse.cymath.hello_vinet.thermal_lenses` method
for a direct calculation. Using the same parameters from before we find the
thermal lens as

.. jupyter-execute::

    from finesse.cymath.hello_vinet import thermal_lenses

    Z_coat_per_W, Z_bulk_per_W = thermal_lenses(
        r, a, h, w, material, epsilon_bulk, epsilon_coat
    )

    plt.plot(r, Z_coat_per_W)
    plt.xlabel("r [m]")
    plt.ylabel("OPD [m]")

The returned 1D arrays are the optical path difference (OPD) in meters.
This is the extra length difference the beam will experience on a single pass
through the mirror. Again this has not been scaled for any incident power yet.


Thermoelastic surface deformation
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

todo
