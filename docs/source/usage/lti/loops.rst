.. include:: /defs.hrst

Closing control loops
~~~~~~~~~~~~~~~~~~~~~

Discuss the difference in Finesse between DC and AC closed loop control.

DC control loops - 'lock'
*************************

DC control loops are used to manually adjust the degrees of freedom (DOFs) in an
optical system based on error signal measurements, until the error signals are
smaller than a specified accuracy. Several |Finesse| Actions have been developed
to facilitate such locking. In particular, the 

**Methods Used for DC Locking**

Denote the set of values of the error signals as the vector :math:`\vec{E}` and the
set of values of the DOFs as the vector :math:`\vec{F}`. 

.. math::
    \begin{gather}
        \begin{bmatrix}
        \Delta E_1 \\ \Delta E_2 \\ ... \\ \Delta E_n
        \end{bmatrix}
        =
        \begin{bmatrix}
        G_{11} & G_{12} & ... & G_{1n} \\ G_{21} & G_{22} & ... & G_{2n} \\ ... & ... & ... & ... \\ G_{n1} & G_{n2} & ... & G_{nn}
        \end{bmatrix}
        \begin{bmatrix}
        \Delta F_1 \\ \Delta F_2 \\ ... \\ \Delta F_n
        \end{bmatrix}
        .
    \end{gather}

**Example: Locking a Dual-Recycled Interferometer**

Here, we present a simplified example for locking of a dual-recycled interferometer,
similar to Advanced Virgo. We seek to lock this interferometer to the dark fringe.
We'll first set up the optical geometry. This geometry uses the same three
modulation frequencies as used in Advanced Virgo for the construction of error
signals.

.. jupyter-execute::

    import numpy as np
    import matplotlib.pyplot as plt
    import finesse
    from finesse.analysis.actions import SetLockGains, RunLocksAdvanced, CheckLinearGrid
    finesse.configure(plotting=True)
    
    kat = finesse.Model()
    kat.parse(
        """
        ###########################################################################
        ###   Variables
        ###########################################################################
        var Larm 2999.8
        var Lprc 12
        var Lsrc 12
        var Mtm  40
        var prmT 0.04835
        var itmT 0.01377
        var srmT 0.4
        var lmichx 5.3662
        var lmichy 5.244
        var f1 6270777
        var f2 9*&f1
        var f3 4/3*&f1

        ###########################################################################
        ###   Input optics
        ###########################################################################
        l L0 125
        s l_mod1 L0.p1 eo1.p1
        mod eo1 &f1 0.1 order=3
        s l_mod2 eo1.p2 eo2.p1
        mod eo2 &f2 0.1 order=3
        s l_mod3 eo2.p2 eo3.p1
        mod eo3 &f3 0.1 order=3
        s l_in eo3.p2 prm.p1 L=53
        #Power recycling mirror
        m prm T=&prmT L=30u Rc=-1430
        s l_prc prm.p2 bs.p1 L=&Lprc
        # Central beamsplitter
        bs bs T=0.5 L=0 alpha=45

        ###########################################################################
        ###   X arm
        ###########################################################################
        s lx bs.p3 itmx.p1 L=&lmichx
        m itmx T=&itmT L=37.5u phi=90 Rc=-1424.6
        s LX itmx.p2 etmx.p1 L=&Larm
        m etmx T=5u L=37.5u phi=90 Rc=1695.0

        ###########################################################################
        ###   Y arm
        ###########################################################################
        s ly bs.p2 itmy.p1 L=&lmichy
        m itmy T=&itmT L=37.5u phi=0 Rc=-1424.5
        s LY itmy.p2 etmy.p1 L=&Larm
        m etmy T=5u L=37.5u phi=0.0 Rc=1696.0

        ###########################################################################
        ###   Signal Recyling Cavity
        ###########################################################################
        s l_src bs.p4 srm.p1 L=&Lsrc
        m srm T=&srmT L=30u Rc=1430.0

        ###########################################################################
        ###   Cavities
        ###########################################################################
        # Arms
        cav cavX itmx.p2.o priority=3
        cav cavY itmy.p2.o priority=3
        # PRC
        cav cavPRW prm.p2.o via=itmx.p1.i priority=2
        cav cavPRN prm.p2.o via=itmy.p1.i priority=2
        # SRC
        cav cavSRW srm.p1.o via=itmx.p1.i priority=1
        cav cavSRN srm.p1.o via=itmy.p1.i priority=1
        """
    )
Now we introduce the degrees of freedom (DOFs) that can be adjusted to
reach lock, the error signals (measured via demodulation at the signal
recycling and power recycling mirrors), and the locks relating the DOFs
to the error signals. Gains are initially (naively) set at unity.

.. jupyter-execute::

    kat.parse(
        """
        ###########################################################################
        ###   Degrees of Freedom, Readouts, and Locks
        ###########################################################################
        dof DARM etmx.dofs.z -1 etmy.dofs.z +1
        dof CARM etmx.dofs.z +1 etmy.dofs.z +1
        dof MICH itmx.dofs.z -1 etmx.dofs.z -1 itmy.dofs.z +1 etmy.dofs.z +1
        dof PRCL prm.dofs.z +1
        dof SRCL srm.dofs.z -1

        readout_rf rd_sr_f1 srm.p2.o f=&eo1.f phase=0 output_detectors=True
        readout_rf rd_pr_f1 prm.p1.o f=&eo1.f phase=0
        readout_rf rd_pr_f2 prm.p1.o f=&eo2.f phase=0
        readout_rf rd_pr_f3 prm.p1.o f=&eo3.f phase=0

        lock DARM_lock rd_sr_f1.outputs.I DARM.DC 1 1e-9
        lock CARM_lock rd_pr_f1.outputs.I CARM.DC 1 1e-9
        lock MICH_lock rd_pr_f2.outputs.Q MICH.DC 1 1e-9
        lock PRCL_lock rd_pr_f3.outputs.I PRCL.DC 1 1e-9
        lock SRCL_lock rd_pr_f2.outputs.I SRCL.DC 1 1e-9
        """
    )

At this point, it would typically be necessary to perform 'pre-tuning' steps to
move the system close enough to lock for the DC control loops to succeed. Here,
however, because the geometry is relatively simple and higher-order modes are not
considered, the system is locked as defined. We can therefore kick the system
away from lock, changing one or more DOFs, and observe whether the control loops
succeed in bringing the system back to lock. Below, we explore simultaneous deviations
in the common arm length CARM and the differential arm length DARM, varying them from
their set points over the ranges (-0.01 m, 0.01 m) and (-0.03 m, 0.03 m), respectively.
For each deviation, we store the number of iterations of the locking procedure required
to reach lock---or ``None`` if the locking does not converge within the maximum number
of iterations (100). We then display the number of iterations required for each
deviation. Any pixel with 25 or more iterations is the same color, and a white pixel
indicates that the locking exceeded the maximum number of iterations.

.. jupyter-execute::

    num_points = 7
    DARM_values = np.linspace(-0.03, 0.03, num_points)
    CARM_values = np.linspace(-0.02, 0.02, num_points)
    # Array to store results.
    iter_list = np.zeros((2,num_points,num_points))
    for ind_D, val_D in enumerate(DARM_values):
        for ind_C, val_C in enumerate(CARM_values):
            # Reset parameters to their set points
            kat_original = kat.deepcopy()
            kat_newton = kat.deepcopy()
            # Deviate DARM and CARM from their setpoints
            kat_original.DARM.DC = val_D
            kat_original.CARM.DC = val_C
            kat_newton.DARM.DC = val_D
            kat_newton.CARM.DC = val_C
            # Try to lock with the original algorithm
            sol_original = RunLocksAdvanced(method="original", exception_on_fail=False,
                                    no_warning=True, max_iterations=100).run(kat_original)
            if sol_original.iters > 99:
                iter_list[0, ind_D, ind_C] = None
            else:
                iter_list[0, ind_D, ind_C] = sol_original.iters

            # Try to lock with the Newton's Method algorithm
            sol_newton = RunLocksAdvanced(method="newton", exception_on_fail=False, display_progress=False,
                                  no_warning=True, max_iterations=100).run(kat_newton)
            if sol_newton.iters > 99:
                iter_list[1, ind_D, ind_C] = None
            else:
                iter_list[1, ind_D, ind_C] = sol_newton.iters

    fig, axs = plt.subplots(1,2)
    im1 = axs[0].imshow(iter_list[0], extent=[-0.02,0.02,-0.03,0.03], aspect=2/3, vmax=25)
    im2 = axs[1].imshow(iter_list[1], extent=[-0.02,0.02,-0.03,0.03], aspect=2/3, vmax=25)
    axs[0].set_xlabel("CARM Deviation (m)", fontsize=10)
    axs[1].set_xlabel("CARM Deviation (m)", fontsize=10)
    axs[0].set_ylabel("DARM Deviation (m)", fontsize=10)
    axs[1].set_ylabel("DARM Deviation (m)", fontsize=10)
    axs[0].set_title("Original Method",fontsize=12)
    axs[1].set_title("Newton's Method")
    fig.subplots_adjust(right=0.8, wspace=0.75)
    cbar_ax = fig.add_axes([0.1, 0.2, 0.7, 0.5])
    cbar_ax.axis('off')
    fig.colorbar(im1,ax=cbar_ax, location="bottom",
                 orientation="horizontal", label="Number of Iterations to Lock")

The resulting plots, with the variable ``num_points`` set to 21, are shown below.
We observe that locking with Newton's method requires, in general, far fewer iterations
to converge over this parameter space. In particular, it converges over this entire
region, whereas the original method fails on the exterior of the region.

.. figure:: images/OriginalVsNewtonLocking.*
   :align: center
   
To observe how much larger the region of convergence is for Newton's method is compared
to the original method, we repeat this procedure over larger simultaneous deviations of
DARM and CARM: CARM is varied over (-0.06 m, 0.06 m); DARM over (-0.08 m, 0.08 m).
As shown below, Newton's method converges for a much larger fraction of this region
than the original method.
   
.. figure:: images/OriginalVsNewtonLockingExtended.*
   :align: center

AC control loops
****************

AC control loops are about shaping feedback and looking and control loop stability, etc.