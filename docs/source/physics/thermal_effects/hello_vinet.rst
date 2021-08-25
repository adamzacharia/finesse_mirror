.. include:: /defs.hrst


Thermal lensing and deformations using  Hello-Vinet
**************************************************

A small fraction of power is absorbed from an incident beam whenever
it transmits through or reflects from a physical optical component.
This absorbed power is dumped into the optic in the form of heat.
Two main effects are apparent when this occurs; a thermal gradient develops
within the substrate of the optic and the refractive index changes, the
thermo-refractive effect; and the optic expands and deforms itself and any reflective surface,
the thermo-elastic effect.

Determining how these processes affect the optical field usually requires finite
element analysis tools solving the thermal diffussion and
linear elastic problems for a 3D geometry. Alternatively there
are also a collection of analytic solutions for on-axis cylindrically
symmetric heating beams interacting with a cylindrical mirror.
These formulae are known as the Hello-Vinet equations within the
gravitational wave community, after the two authors who derived
them. A farily comprehensive review article :cite:`vinet_liv_rev` exists
which summarises the work by Vinet.

Finesse provides some of the Hello-Vinet calculations which
can all be found in :py:mod:`finesse.cymath.hello_vinet`.

Steady state substrate temperature
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

The thermo-refractive effect generates a thermal lens within
the substrate of an optic. The temperature change throughout
the substrate can be found using the following function:

.. jupyter-execute::

    import finesse
    import numpy as np
    import matplotlib.pyplot as plt
    import finesse.cymath.hello_vinet as hv
    from finesse.materials import FusedSilica
    finesse.init_plotting()

    a = 0.17 # mirror radius
    h = 0.2  # mirror thickness
    w = 53e-3 # spot size radius
    r = np.linspace(-a, a, 50) # radial points
    z = np.linspace(-h/2, h/2, 100) # longitudinal points
    material = FusedSilica

    T_coat_per_W, T_bulk_per_W = hv.substrate_temperatures(
        r, z, a, h, w, material
    )

The returned arrays are temperature change per Watt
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

The effective thermal lens due to this temperature change throughout the substrate
is computed with the integral

.. math::

    Z(r) = \frac{dn}{dT} \int T(r,z) dz

The above :meth:`finesse.cymath.hello_vinet.substrate_temperatures` outputs can be numerically integrated, but
we can also use the :meth:`finesse.cymath.hello_vinet.thermal_lenses` method
for a direct calculation. Using the same parameters from before we find the
thermal lens with

.. jupyter-execute::

    Z_coat_per_W, Z_bulk_per_W = hv.thermal_lenses(
        r, a, h, w, material
    )

    plt.plot(r, Z_coat_per_W)
    plt.xlabel("r [m]")
    plt.ylabel("OPD [m]")

The returned 1D arrays are the optical path difference (OPD) in meters.
This is the extra length difference the beam will experience on a single pass
through the mirror. Agai    n this has not been scaled for any incident power yet.


Thermal displacements
~~~~~~~~~~~~~~~~~~~~~

Displacements within an optic are also caused by the thermal expansion of
a material as it heats up. An Incident HG00 beam deform the
surfaces of the mirrors as well as slightly expand the substrate.

Substrate displacements from coating absorption can be
computed with:

.. jupyter-execute::

    w = 53e-3
    a = 170e-3 # radius
    h = 0.2 # thickness
    z = np.linspace(-h/2, h/2, 1000)
    r = np.linspace(-a, a, 100)
    # z displacement throughout the substrate
    U_z_coat = hv.substrate_thermal_expansion_depth(r, z, a, h, w, FusedSilica)

    plt.contourf(r, z, U_z_coat)
    plt.colorbar(label='z displacement [m]')
    plt.xlabel("r [m]")
    plt.ylabel("z [m]")
    plt.title("Coating thermal deformtion")

We can also just plot the surface deformation on the absorbing side.

.. jupyter-execute::

    w = 53e-3
    a = 170e-3 # radius
    h = 0.2 # thickness
    r = np.linspace(-a, a, 100)

    U_s_coat = hv.surface_deformation_coating_heating(r, a, h, w, FusedSilica)

    plt.plot(r, U_s_coat)
    plt.ylabel('Surface displacement [m/W]')
    plt.xlabel("r [m]")
    plt.title("Coating absorption surface deformation")

Care should be taken when using these deformation calculations in simulations
to ensure that the correct coordinate system is being used. For example,
ITM and ETM when modelled with mirrors in Finesse, typically the ITM HR surface
is on the port 2 side, whereas for the ETM it is on the port 1 side. Positive z
direction for mirrors are for the surface normal on the port 1 side.

In such cases the above :meth:`hv.surface_deformation_coating_heating` should give
the correct displacement for a beam incident on the port 2 side of a mirror,
making it the correct displacement for the ITM mirror.
