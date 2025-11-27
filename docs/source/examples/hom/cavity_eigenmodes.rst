

.. _example_cavity_eigenmodes:

Cavity eigenmodes
-----------------

Optical cavities, such as Fabry-Perot cavities, typically have a complex mix of both
longitudinal and transverse resonant :ref:`modes <cav_eigenmode>`. The properties of such modes is usually
characterised by the :ref:`free spectral range <cavity_fsr>` and the :ref:`accumulated
roundtrip gouy phase <accumulated_gouy_phase>` cavity parameters. Using these parameters
you can determine how each transverse mode will resonate relative to other optical modes
and frequencies.

This simple analysis isn't however easily applicable to more complex scenarios where
optical defects are present in the cavity. In such cases the usual Hermite-Gaussian
modal basis no longer describes the system and each higher order mode can experience
different losses.

|Finesse| contains tools to analyse such effects. One of these is the :kat:analysis:`eigenmodes`
analysis. This analysis calculates the round trip matrix operator in the
:ref:`Hermite-Gaussian<hom_couplings>` basis and performs an eigen-decomposition on it to determine the
eigenvalues and eigenvectors. The eigenvalues provide information about the relative
phases and amplitudes of each resonant mode of the cavity. The eigenvectors tell us what
mix of HG modes make up a particular resonance. This type of analysis is a much faster
way to study the resonances of a cavity compared to scanning the cavity length or laser
frequency whilst injecting higher order modes, as is typically done with other tools and
with older versions of |Finesse|.

We start with a simple optical cavity based on an Advanced LIGO arm cavity:

.. jupyter-execute::

    import numpy as np
    import matplotlib.pyplot as plt
    import finesse
    from finesse.knm import Map
    from finesse.utilities.maps import circular_aperture

    finesse.init_plotting()

    model = finesse.Model()
    model.parse(
        """
        l l1
        mod mod1 f=9.1M midx=0.1
        m m1 R=0.984 T=0.014 Rc=-1940
        m m2 R=1 T=0 Rc=2245
        link(l1, mod1, m1, 3994, m2)
        cav cavity m2.p1.o
        modes(maxtem=2)

        fd E_arm m2.p1.i l1.f  # Field detector
        """
    )

We have included HG modes up to order 2 and also a field detector to output the HG mode
content within the arm.

The :kat:analysis:`eigenmodes` analysis is simple to call as shown below. For this
simulation we are running multiple eigenmode analyses at the frequency of the :ref:`carrier <input_fields>`
and those of two radio-frequency sidebands. Lastly we perform a typical cavity scan
using :kat:analysis:`xaxis`.

.. jupyter-execute::

    sol = model.run(
        """
        series(
            eigenmodes(cavity, -mod1.f, name="l9"),
            eigenmodes(cavity, 0,       name="c0"),
            eigenmodes(cavity, mod1.f,  name="u9"),
            xaxis(m2.phi, lin, -10, 190, 500, name="scan")
        )
        """
    )

    print(sol)

The overall ``series`` solution then contains the solutions for each of the analyses it
contains. As we have given names to the analyses we can access each one by name using
e.g. ``sol["scan"]``, ``sol["c0"]``, etc.

.. jupyter-execute::

    sol_c0 = sol["c0"]

.. note::

    We can access documentation for the ``EigenmodesSolution`` using ``help(sol_c0)``
    or, if in an interactive terminal such as IPython, ``sol_c0??``.

We can see this has returned multiple outputs, such as the round-trip matrix operator
which we perform the eigen-decomposition on along with various other outputs.

The ``xaxis`` cavity scan can be plotted using:

.. jupyter-execute::

    plt.semilogy(abs(sol["scan"]["E_arm"])**2);

where we can see that only a single mode is present. This is to be expected as we have a
perfect optical system; likewise, if we print the eigenvalues and eigenvectors, we see
we have an identity matrix of vectors,

.. jupyter-execute::

    sol["c0"].eigvectors

and each eigenvalue is identical in magnitude with a differing phase.

.. jupyter-execute::

    print(abs(sol["c0"].eigvalues))
    print(np.angle(sol["c0"].eigvalues))

The phase difference between each mode is just the round-trip gouy phase difference
between each mode order.

The eigenvalue amplitude tells us about the roundtrip loss of the eigenmode. The power
loss in the i-th eigenmode is simply:

.. math::

    L_{i, rt} = 1 - |\gamma_i|^2

which in this case is just equal to the transmission of our input mirror as that is the
only source of loss.

When you have an array of HG mode amplitudes the optical field can be plotted easily
using the utility function :func:`.plot_field`. This can be used to visually inspect
each mode. The :class:`.EigenmodesSolution` itself also has a :func:`.plot_field`
function which plots a given eigenmode using the beam parameter used in the
calculation. We should see the usual HG eigenmodes.

.. jupyter-execute::

    from finesse.plotting import plot_field

    plot_field(
        model.homs,
        sol["c0"].eigvectors[:, 0],
        model.cavity.source.q
    )
    sol["c0"].plot_field(mode_idx=1)

Adding defects
~~~~~~~~~~~~~~

The most dominant effect that determines the eigenmodes of an optical cavity is the
shape of mirror apertures.

This type of complex features is possible to be simulated with |Finesse| using `maps`. These
describe the amplitude and phase offsets that an optical field experiences when
interacting with an element. We can create an amplitude aperture that is similar to the
Advanced LIGO mirror shape. A value of ``1`` means the beam is left unchanged and ``0``
attenuates it.

.. jupyter-execute::

    x = y = np.linspace(-0.17, 0.17, 100)
    ligo_ap = circular_aperture(x, y, 0.17)
    ligo_ap[:, abs(y) >= 0.163] = 0
    model.m1.surface_map = Map(x, y, amplitude=ligo_ap)
    model.m2.surface_map = Map(x, y, amplitude=ligo_ap)

    # Plot the aperture we are applying.
    plt.pcolormesh(x, y, ligo_ap, rasterized=True, shading="auto")
    plt.gca().set_aspect("equal")
    plt.colorbar();

Note that the Advanced LIGO mirrors are not perfectly round as they have flat edges on
which the suspension wires are attached.

With the finite apertures added we can then re-run the eigenmode analysis and plot each
eigenmode. We should see that we do not have perfect HG modes anymore. They are actually
a more complex mix of :ref:`Laguerre<hom_laguerre>` and Hermite Gaussian modes, due to the combination of
circular aperture with the flat edges.

.. jupyter-execute::

    sol_aperture = model.run("eigenmodes(cavity, 0, name='c0')")

    for i in range(len(model.homs)):
        plot_field(
            model.homs,
            sol_aperture.eigvectors[:, i],
            model.cavity.source.q
        )

This type of analysis can obviously be expanded to much higher numbers of modes using``maxtem``. In such cases
you will find there are essentially an infinite number of optical modes, but larger
modes will quickly become clipped and have large roundtrip losses.

.. note::

    It should be noted that the order of the eigenmodes is not guaranteed in any way.
    They may appear to be sensibly organised in simple cases, but when more complex
    systems are studied they will jump around. This makes analysing the eigenmode
    information somewhat challenging as you must sort them by some appropriate metric
    for analysing them.

:jupyter-download-script:`Click to download example as python script <cavity_eigenmodes>`

:jupyter-download-nb:`Click to download example as Jupyter notebook <cavity_eigenmodes>`
