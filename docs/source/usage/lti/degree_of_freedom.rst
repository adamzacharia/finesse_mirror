.. include:: /defs.hrst

.. _degree_of_freedom:

========================
Using degrees of freedom
========================

.. kat:element:: degree_of_freedom

The :kat:command:`degree_of_freedom` command can be useful when building control loops, but also
for tuning interferometes and any other situation where you want to change multiple
parameters of the model at the same time.

The typical degrees of freedom in an interferometer are :cite:`PhDMaggiore`:

    - DARM: Differential ARM length. The output channel of the detector. Generally
      operated with a small DC offset relative to the dark fringe
      conditions. :math:`L_N - L_N`
    - CARM: Common ARM length. Used to keep the arms on resonance. :math:`\frac{L_N +
      L_W}{2}`
    - MICH: Controls the short arms of the Michelson and determines the fringe at the
      dark port. :math:`l_N - l_W`

.. figure:: /images/dof_maggiore.png

    Simplified layout of AdV+ :cite:`PhDMaggiore`

Creating a basic version of this interferometer.

.. jupyter-execute::

    import finesse
    import matplotlib.pyplot as plt
    from finesse.analysis.actions import Xaxis, Minimize

    finesse.init_plotting()

    base_model = finesse.Model()
    base_model.parse(
        """
        laser l1 P=1
        bs bs1 R=0.5 T=0.5

        m ITMy R=0.9 T=0.1
        m ITMx R=0.9 T=0.1

        m ETMy R=1 T=0
        m ETMx R=1 T=0

        link(l1, bs1)
        link(bs1.p2, 1, ITMy.p1)
        link(bs1.p3, 1, ITMx.p1)

        link(ITMy.p2, 1, ETMy.p1)
        link(ITMx.p2, 1, ETMx.p1)

        pd out bs1.p4.o
        """
    )

You can inspect the available degrees of freedom for a model component by accessing
their ``.dofs`` namespace:

.. jupyter-execute::

   base_model.ETMy.dofs

Every degree of freedom is coupled to a parameter of the component and has DC and AC
attributes. For tuning the interferometer we are interested in the ``z.DC`` attribute.

.. jupyter-execute::

    base_model.ETMy.dofs.z.DC

We can see it is directly coupled to the ``phi`` attribute of the mirror. Now we create
a copy of this model with the standard degrees of freedom defined.

.. jupyter-execute::

    dof_model = base_model.deepcopy()
    dof_model.parse(
        """
        dof DARM ETMy.dofs.z -1 ETMx.dofs.z +1
        dof CARM ETMy.dofs.z +1 ETMx.dofs.z +1
        dof MICH ITMy.dofs.z -1 ITMx.dofs.z +1
        """
    )

We can reference the ``MICH`` degree of freedom to tune the dark port of the
interferometer.

.. jupyter-execute::

    from finesse.analysis.actions import Minimize

    out = dof_model.run(
        Minimize(dof_model.out, dof_model.MICH.DC, xatol=1e-15, fatol=1e-15)
    )
    dof_model.run()['out']

Inspecting the mirror tunings, we can see that they are :ref:`referencing <_symbolics>`
the ``MICH.DC`` degree of freedom.

.. jupyter-execute::

    display(dof_model.ITMy.dofs.z.DC)
    print(f"{dof_model.ITMy.dofs.z.DC.eval()=} degrees")
    display(dof_model.ITMx.dofs.z.DC)
    print(f"{dof_model.ITMx.dofs.z.DC.eval()=} degrees")
    display(dof_model.MICH.DC)

Note that in the base model without the degrees of freedom defined, you can still change
the mirror tuning by referencing the ``phi`` attribute directly.

.. jupyter-execute::

    sol_phi = base_model.run(
        Xaxis(base_model.ETMy.phi, "lin", -180, 180, 200, relative=False)
    )
    sol_phi.plot()

But in the model with the degrees of freedom defined, you can no longer control the
mirror tuning directly.

.. jupyter-execute::
    :raises: ExternallyControlledException

    dof_model.run(Xaxis(dof_model.ETMy.phi, "lin", -180, 180, 200, relative=False))

It is still possible to move individual mirrors by defining additional degrees of
freedom.

.. jupyter-execute::

    dof_model.parse(
        """
        dof ETMy_phi ETMy.dofs.z +1
        """
    )
    # reset the degree of freedom so both models are in identical state
    dof_model.MICH.DC = 0
    sol_ETMyDC = dof_model.run(
        Xaxis(dof_model.ETMy_phi.DC, "lin", -180, 180, 200, relative=False)
    )

    plt.plot(sol_phi.x1, sol_phi["out"], label="ETMy.phi")
    plt.plot(sol_ETMyDC.x1, sol_ETMyDC["out"], label="ETMy_phi.DC", ls="--")
    plt.xlabel("ETMy position")
    plt.ylabel("Power")
    plt.title("Comparison of scanning with `.phi` and with the dof")
    plt.show()

When using degrees of freedom, it is safest to never access the component attributes
directly. Manually adjusting the value of a degree of freedom maintains all the symbolic
relationships, but manually adjusting the component attribute directly will break it.

.. jupyter-execute::

    manual_model = dof_model.deepcopy()

    display(manual_model.ETMy_phi.DC)
    display(manual_model.ETMy.phi)

    out = manual_model.run(Xaxis(manual_model.ETMy_phi.DC, 'lin', -180, 180, 200))
    out.plot()

    print("Adjusting degree of freedom DC parameter")
    manual_model.ETMy_phi.DC = 45

    display(manual_model.ETMy_phi.DC)
    display(manual_model.ETMy.phi)
    display(f"{manual_model.ETMy.phi.eval()=}")

    print("Adjusting mirror tuning directly")
    manual_model.ETMy.phi = 90

    display(manual_model.ETMy_phi.DC)
    display(manual_model.ETMy.phi)

    out = manual_model.run(Xaxis(manual_model.ETMy_phi.DC, 'lin', -180, 180, 200))
    out.plot()

    manual_model.ETMy_phi.DC = 45

    display(manual_model.ETMy_phi.DC)
    display(manual_model.ETMy.phi)
