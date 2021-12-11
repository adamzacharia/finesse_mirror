.. include:: /defs.hrst

.. _example_frequency_dependant_squeezing:

Frequency dependant squeezing
-----------------------------

Gravitational wave detectors use squeezed light (a special quantum state of light) to
improve their sensitivity. Using just squeezed light however can only reduce the
radiation pressure noise or the shot-noise components of the quantum noise not both
simultaneously. Using a "filter cavity" :cite:`PhysRevLett.124.171102` rotates the squeezed state in just the right
way so that it suppress radiation pressure noise at low frequency and then rotates
to suppress shot-noise at high frequency at the correct points. These additional cavities
are being installed into current detectors and will be crucial to realising future generations
of detectors---so we need to be able to model them.

In this example we will describe the multiple ways in which you can simulate a filter
cavity. This can be done in a rigorous way or in a more approximate manner. Depending on
what you want to achieve either option can be used.

To begin with we will need a model of a detector. For this example we will use a base
model that is similar to Cosmic Explorer, a proposed 40km long detector.

.. jupyter-execute::

    import numpy as np
    import finesse
    import matplotlib.pyplot as plt
    finesse.init_plotting()

    base = finesse.Model()
    base.parse("""
    variable ITM_T 0.014
    variable L_ARM 40k
    variable FC_detune 7.3 # Hz

    l l1 P=165
    link(l1, PRM)
    # ------------------------------------------------------------------------------
    # Power recycling cavity
    # ------------------------------------------------------------------------------
    m PRM T=0.03 L=40u phi=0
    s PRC PRM.p2 BS.p1 L=53.0
    bs BS R=0.5 T=0.5
    # ------------------------------------------------------------------------------
    # X-arm
    # ------------------------------------------------------------------------------
    s lx BS.p3 ITMX.p1 L=0
    m ITMX T=&ITM_T L=0u phi=0
    s LX ITMX.p2 ETMX.p1 L=&L_ARM
    m ETMX T=5u L=40u phi=0
    # ------------------------------------------------------------------------------
    # Y-arm
    # ------------------------------------------------------------------------------
    s ly BS.p2 ITMY.p1 L=0
    m ITMY T=&ITM_T L=0u phi=90
    s LY ITMY.p2 ETMY.p1 L=&L_ARM
    m ETMY T=5u L=40u phi=90
    # Signal recycling cavity
    s SRC BS.p4 SRM.p1 L=20
    m SRM T=0.02 L=0 phi=0
    # ------------------------------------------------------------------------------
    # Output optics
    # ------------------------------------------------------------------------------
    dbs OFI
    link(SRM.p2, OFI.p1)
    readout_dc AS OFI.p3.o
    # ------------------------------------------------------------------------------
    # Squeezer
    # ------------------------------------------------------------------------------
    sq sqz db=10
    link(sqz, OFI.p2)
    # ------------------------------------------------------------------------------
    # suspensions
    # ------------------------------------------------------------------------------
    free_mass ITMX_sus ITMX mass=320
    free_mass ETMX_sus ETMX mass=320
    free_mass ITMY_sus ITMY mass=320
    free_mass ETMY_sus ETMY mass=320
    # ------------------------------------------------------------------------------
    # Degrees of Freedom
    # ------------------------------------------------------------------------------
    dof STRAIN LX.dofs.h +1  LY.dofs.h -1

    # signal generator
    sgen sig STRAIN

    qnoised NSR AS.p1.i nsr=True

    fsig(1)
    """)

We can plot the quantum noise limited sensitivity using the code below. In this code
we switch the squeezer on and off and also rotate the squeezing angle to see how the
quantum noise shape changes.

.. jupyter-execute::

    with base.temporary_parameters():
        # No squeezing
        base.sqz.db = 0
        base.sqz.angle = 0
        sol_no_sqz = base.run("xaxis(fsig, log, 1, 5k, 100)")
        # Squeezing
        base.sqz.db = 10
        base.sqz.angle = 90
        sol_shot_sqz = base.run("xaxis(fsig, log, 1, 5k, 100)")
        # Squeezing
        base.sqz.db = 10
        base.sqz.angle = 0
        sol_rp_sqz = base.run("xaxis(fsig, log, 1, 5k, 100)")

    plt.loglog(sol_no_sqz.x1, abs(sol_no_sqz['NSR']), label='No squeezing')
    plt.loglog(sol_shot_sqz.x1, abs(sol_shot_sqz['NSR']), label='Shot-noise squeezing')
    plt.loglog(sol_rp_sqz.x1, abs(sol_rp_sqz['NSR']), label='Rad. pressure squeezing')
    plt.legend()
    plt.xlabel("Frequency [Hz]")
    plt.ylabel("Sensitivity [h/sqrt{Hz}]");

We can see that by changing the squeezing angle we can improve the noise at high or
low frequencies, but not both simultaneously.

The quick method using symbolics
================================

A filter cavity is essentially just rotating the squeezing angle in the correct manner.
Therefore we can approximate it by just using a symbolic equation and applying
it to the squeezer elements `angle` parameter. Ignoring losses the equation we need is

.. math::
    \phi = \phi_0 + \arctan\left(\frac{\Omega^2 - \Delta^2}{\Omega^2 + \Delta^2}\right).

Here :math:`\phi_0` is an offset to arctan method to ensure the correct DC rotation is used
, :math:`\Omega = 2\pi\f_{\mathrm{sig}}`, and :math:`\Delta` is the detuning frequency
which specifies at what frequency the squeezed state rotates. This should be around the
corner frequency between the radiation pressure and shot noise contributions.

.. note::

    This method is particularly useful if you are not interested in modelling the specific
    technical details of the filter cavity, such as the filter cavity losses, or mode
    matching from the cavity into the detector.

We can use normal numpy math function and apply them to the Finesse 3.0 symbolic
variable references for the signal frequency and detuning frequency. Once that is
done we just simply run the model.

.. jupyter-execute::

    with base.temporary_parameters():
        base.FC_detune.value = 7.2
        base.sqz.db = 10
        # Give the variable references shorter names
        fsig = base.fsig.f.ref
        delta_f = base.FC_detune.ref
        # set the squeezing angle to be a symbolic function
        base.sqz.angle = (
            45 + 180/np.pi * np.arctan((fsig**2-delta_f**2)/(fsig**2 + delta_f**2))
        )
        print(base.sqz.angle) # print to see how it turned out
        sol_fc_sqz = base.run("xaxis(fsig, log, 1, 5k, 100)")

    plt.loglog(sol_no_sqz.x1, abs(sol_no_sqz['NSR']), label='No squeezing')
    plt.loglog(sol_shot_sqz.x1, abs(sol_shot_sqz['NSR']), label='Shot-noise squeezing')
    plt.loglog(sol_rp_sqz.x1, abs(sol_rp_sqz['NSR']), label='Rad. pressure squeezing')
    plt.loglog(sol_fc_sqz.x1, abs(sol_fc_sqz['NSR']), label='Filter cavity')
    plt.legend()
    plt.xlabel("Frequency [Hz]")
    plt.ylabel("Sensitivity [h/sqrt{Hz}]");

Some experimentation will be needing in choosing :math:`\phi_0` and :math:`\Delta`
correctly and once that is done we should see we reduce the noise across the whole
frequency range.

An alternative method is to use a minimization routine at each signal frequency
and optimise the noise with respect to the squeezing angle. We can easily add this
using the `minimize` action on the `xaxis` `pre_step` event.

.. jupyter-execute::

    # Run an optimiser to find ideal rotation
    sol_opt_sqz = base.run("xaxis(fsig, log, 1, 5k, 100, pre_step=minimize(NSR, sqz.angle))")

    plt.loglog(sol_no_sqz.x1, abs(sol_no_sqz['NSR']), label='No squeezing')
    plt.loglog(sol_fc_sqz.x1, abs(sol_fc_sqz['NSR']), label='Filter cavity (symbolic)')
    plt.loglog(sol_opt_sqz.x1, abs(sol_opt_sqz['NSR']), label='Filter cavity (optimized)', ls='--')
    plt.legend()
    plt.xlabel("Frequency [Hz]")
    plt.ylabel("Sensitivity [h/sqrt{Hz}]");

As can be seen the symbolic and optimised version give the same improvements. The optimal
squeezing angle can be extracted from the minimizsation solutions using

.. jupyter-execute::

    # Extract every optimisisation solution (`x`) from all the pre-step minimize actions
    opt_angle = sol_opt_sqz["pre_step", "minimize"].x
    plt.semilogx(sol_opt_sqz.x1, opt_angle)
    plt.xlabel("Frequency [Hz]")
    plt.ylabel("Optimal squeezing angle [deg]");

The optimization method can be used to determine the ideal rotation. Consider a case
where we have a detuned SRC:

.. jupyter-execute::

    with base.temporary_parameters():
        base.FC_detune.value = 7.2
        base.SRM.phi += 0.1 # Detune slightly
        base.sqz.db = 10
        # Give the variable references shorter names
        fsig = base.fsig.f.ref
        delta_f = base.FC_detune.ref
        # set the squeezing angle to be a symbolic function
        base.sqz.angle = (
            45 + 180/np.pi * np.arctan((fsig**2-delta_f**2)/(fsig**2 + delta_f**2))
        )
        sol_fc_sqz = base.run("xaxis(fsig, log, 1, 5k, 100)")
        # Run an optimiser to find ideal rotation
        base.sqz.angle = 0
        sol_opt_sqz = base.run("xaxis(fsig, log, 1, 5k, 100, pre_step=minimize(NSR, sqz.angle))")

        plt.loglog(sol_no_sqz.x1, abs(sol_no_sqz['NSR']), label='No squeezing')
        plt.loglog(sol_fc_sqz.x1, abs(sol_fc_sqz['NSR']), label='Filter cavity (symbolic)')
        plt.loglog(sol_opt_sqz.x1, abs(sol_opt_sqz['NSR']), label='Filter cavity (optimized)')
        plt.legend()
        plt.xlabel("Frequency [Hz]")
        plt.ylabel("Sensitivity [h/sqrt{Hz}]");
        plt.title("Detuned SRC");
        plt.figure()
        # Extract every optimisisation solution (`x`) from all the pre-step minimize actions
        opt_angle = sol_opt_sqz["pre_step", "minimize"].x
        plt.semilogx(sol_opt_sqz.x1, opt_angle)
        plt.xlabel("Frequency [Hz]")
        plt.ylabel("Squeezing angle [deg]")
        plt.title("Optimised squeezing angle")

We can see that the optimised version still maintains a perfect reduction in quantum noise.
The symbolic case shows how much a filer cavity would be affected by such a detuning. In
such a case a single filter cavity cannot correct this squeezing misrotation.

A more realistic model
======================

To do...
