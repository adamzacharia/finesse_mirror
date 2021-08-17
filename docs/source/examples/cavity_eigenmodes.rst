.. include:: /defs.hrst

.. _example_cavity_eigenmodes:

Cavity Eigenmodes
-----------------

Optical cavities, such as Fabry-Perots, typically have a complex mix of both longitudinal and transverse
resonant modes. The properties of such modes is usually characterised by the cavity parameters
the Free-Spectral-Range and the accumulated roundtrip Gouy Phase. Using these parameters you can
determine how each transverse mode will resonante relative to other modes and multiple frequencies.

However, this simple analysis isn't easily applicable to more complex scenarios where optical defects are
present in the cavity. In such cases the usual Hermite-Gaussian modal basis no longer describes the
system and each higher order mode can experience different losses.

In |Finesse| 3 we have introduced new analysis options, one of these is the ``eigenmode`` analysis.
This analysis calculates the round trip matrix operator in the Hermite-Gaussian basis and performs
and eigen-decomposition on it to determine the eigenvalues and eigenvectors. The eigenvalues provide
information about the relative phases and amplitudes of each resonant mode of the cavity. The
eigenvectors tell us what mix of HG modes make up a particular resonance. This type of analysis
is a much faster way to study the resonances of a cavity compared to scanning the cavity length or
laser frequency whilst injecting higher order modes.

We start with a simple optical cavity based on an aLIGO arm cavity:

.. jupyter-execute::

    import numpy as np
    import matplotlib.pyplot as plt
    import finesse
    from finesse.knm.maps import Map
    from finesse.utilities.maps import circular_aperture

    finesse.init_plotting()

    model = finesse.Model()
    model.parse("""
    l l1
    mod mod1 f=9.1M midx=0.1
    m m1 R=0.984 T=0.014 Rc=-1940
    m m2 R=1 T=0 Rc=2245
    link(l1, mod1, m1, 3994, m2)
    cav cavity m2.p1.o
    modes(maxtem=2)

    fd E_arm m2.p1.i l1.f # Field detector
    """)

We have included HG modes up to order 2 and also a field detector to output the HG mode content
within the arm.

The ``eigenmode`` analysis is simple to call as shown below. For this simulation we
are running multiple eigenmode analyses for the carrier and two radio-frequency
sidebands. Lastly we perform a typical cavity scan using ``xaxis``.

.. jupyter-execute::

    sol = model.run("""
    series(
        eigenmodes(cavity, -mod1.f, name='l9'),
        eigenmodes(cavity, 0,       name='c0'),
        eigenmodes(cavity, mod1.f,  name='u9'),
        xaxis(m2.phi, lin, -10, 190, 500, name='scan')
    )
    """)

    print(sol)

The overall solution then contains the solutions for each of the separate analyses.
As we have given names to the analyses we can access each one with ``sol["scan"]``,
``sol["c0"]``, etc. We can print the help for the ``EigenmodesSolution`` to see
the documentation for it.

.. jupyter-execute::

    sol_c0 = sol['c0']
    sol_c0??

We can see this has returned multiple outputs, such as the roundtrip matrix operator
which we perform the eigen-decomposition on along with various other outputs.

The ``xaxis`` cavity scan can be plotted using:

.. jupyter-execute::

    plt.semilogy(abs(sol['scan']['E_arm'])**2);

where we can see that only a single mode is present. Which is to be expected as we have a
perfect optical system. Like wise if we print the eigenvalues and eigenvectors, we see we
have an identity matrix of vectors,

.. jupyter-execute::

    sol['c0'].eigvectors

and each eigenvalue is identical in magnitude with a differing phase.

.. jupyter-execute::

    print(abs(sol['c0'].eigvalues))
    print(np.angle(sol['c0'].eigvalues))

The phase difference between each mode is just the roundtrip Gouy phase difference
between each mode order.

The eigenvalue amplitude tells us about the roundtrip loss of the eigenmode.
The power loss in the i-th eigenmode is simply:

.. math::

    L_{i, rt} = 1 - |\gamma_i|^2

which in this case is just equal to the transmission of our input mirror
as that is the only source of loss.

When you have an array of HG mode amplitudes the optical field can be plotted
easily using the utility function ``plot_field``. This can be used to visually
inspect each mode. We should see the usual HG eigenmodes.

.. jupyter-execute::

    from finesse.plotting import plot_field
    plot_field(
        model.homs,
        sol['c0'].eigvectors[:, 0],
        model.cavity.source.qx,
        model.cavity.source.qx
    )
    plot_field(
        model.homs,
        sol['c0'].eigvectors[:, 1],
        model.cavity.source.qx,
        model.cavity.source.qx
    )

Adding defects
~~~~~~~~~~~~~~

The most dominant effect that determines the eigenmodes of an optical
cavity is the shape of mirror apertures.

This type of complex features is added in |Finesse| using `maps`.
These describe the amplitude and phase offsets that an optical
field experiences when interacting with an element. We can
create an amplitude aperture that is similar to the aLIGO mirror shape.
A value of ``1`` means the beam is left unchanged and ``0`` attenuates it.

.. jupyter-execute::

    from finesse.knm.maps import Map
    from finesse.utilities.maps import circular_aperture

    x = y = np.linspace(-0.17, 0.17, 100)
    ligo_ap = circular_aperture(x, y, 0.17)
    ligo_ap[:, abs(y) >= 0.163] = 0
    model.m1.reflection_map = Map(x, y, amplitude=ligo_ap)
    model.m2.reflection_map = Map(x, y, amplitude=ligo_ap)
    # plot aperture we are applying
    plt.pcolormesh(x, y, ligo_ap, rasterized=True, shading='auto')
    plt.gca().set_aspect('equal')
    plt.colorbar()

The aLIGO mirrors are not perfectly round as they have flat edges on
which the suspension wires are attached.

With the finite apertures added we can then re-run the eigenmode analysis
and plot each eigenmode. We should see that we do not have perfect HG modes
anymore. They are actually some more complex mix of Laugerre and Hermite
Gaussian modes, due to the near circular aperture with the flat edges.

.. jupyter-execute::

    sol_aperture = model.run("eigenmodes(cavity, 0, name='c0')")

    for i in range(len(model.homs)):
        plot_field(
            model.homs,
            sol_aperture.eigvectors[:, i],
            model.cavity.source.qx,
            model.cavity.source.qx
        )

This type of analysis can obviously be expanded to much higher ``maxtem``.
In such cases you will find there are essentially an infinite number of
optical modes, but larger modes will quickly become clipped and have
large roundtrip losses.

.. note::

    It should be noted that the order of the eigenmodes is not guaranteed in
    any way. They may appear to be sensibly organised in simple cases, but
    when more complex systems are studied they will jump around. This makes
    analysing the eigenmode information somewhat challenging as you must
    sort them by some appropriate metric for analysing them.
