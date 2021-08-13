.. include:: /defs.hrst


Thermal lensing and deformations for ring heaters
*************************************************

Ring heaters are used to introduce a thermal substrate lens
within an optic and also actuate on the surface curvature
of the mirror. Such devices allow us to compensate for
self-heating from laser beam absorption.

.. jupyter-execute::

    import finesse
    import numpy as np
    import matplotlib.pyplot as plt
    import finesse.cymath.ring_heater as ring_heater
    from finesse.materials import FusedSilica
    finesse.init_plotting()

    a = 0.17 # mirror radius
    b = 56e-3 # LIGO ring heater position
    c = 76e-3 # LIGO ring heater position
    h = 0.2  # mirror thickness
    w = 53e-3 # spot size radius
    r = np.linspace(-a, a, 100) # radial points
    z = np.linspace(-h/2, h/2, 100) # longitudinal points
    material = FusedSilica

    T_rh_per_W = ring_heater.substrate_temperature(r, z, a, b, c, h, material)

    plt.pcolormesh(r, z, T_rh_per_W, rasterized=True, shading='auto')
    plt.colorbar(label='T-T_ext [K]')
    plt.xlabel("Radius [m]")
    plt.ylabel("Depth [m]")

We can also plot the total thermal lens optical path difference
when propagating through the substrate

.. jupyter-execute::

    Z_rh_per_W = ring_heater.thermal_lens(r, a, b, c, h, material)
    plt.plot(Z_rh_per_W)
    plt.xlabel("Radius [m]")
    plt.ylabel("OPD [m]")
