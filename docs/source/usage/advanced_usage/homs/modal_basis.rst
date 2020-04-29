.. include:: /defs.hrst

Defining the modal basis
------------------------

Using the correct modal basis (via beam parameters) at each point
in the model configuration is important for computing couplings
through :ref:`scatter_matrices` and other quantities such as the
spatial distribution :math:`u_{nm}` used for, e.g., calculating beam
profiles. For these reasons, it is necessary to understand how
|Finesse| sets beam parameters at nodes and how you can use this
information to model the systems that you are investigating.

Complete details on the beam tracing algorithm of |Finesse| are
included in :ref:`tracing_manual`, this page will focus on how to
use cavities and manual setting of beam parameters.

.. rubric:: Using cavity objects

It is important in any analysis involving cavities that HOM couplings
are computed using a (propagated) cavity eigenmode as the basis. If the
beam parameters at nodes inside a cavity get set to values which are not
equal to the corresponding cavity eigenmode then we can get mismatches where
there shouldn't be any and / or matches where there should be mismatches.

A key role of the :class:`.Cavity` object is to prevent this from happening
by influencing the beam tracing algorithm when instances of this class
are present in a model. The eigenmodes of all cavities in a model are computed
upon adding it to the model and these are then used to set beam parameters
in the rest of the model via propagating them through the ABCD matrix formalism,
see :ref:`transforming_beam_param` for details on this.

Below is an example highlighting the importance of including Cavity objects
in a model for HOM modelling.

.. jupyter-execute::

    import finesse

    model = finesse.Model()
    # define a configuration with no Cavity object present
    model.parse("""
    l L0 P=1
    s s0 L0.p1 ITM.p1

    m ITM R=0.99 T=0.01 Rc=-2.5
    s sCAV ITM.p2 ETM.p1 L=1
    m ETM R=0.99 T=0.01 Rc=2.5

    # set a beam parameter with w0 = 1 mm, z-z0 = -0.3 m at the laser
    gauss gL0 L0.p1.o w0=1m z=-0.3

    maxtem 4

    # detect the transmitted power
    pd trns ETM.p2.o

    xaxis &ETM.phi lin -180 180 500
    """)

    out_no_cav = model.run()

Now we add a Cavity object to the model and run it again:

.. jupyter-execute::

    # source node is output of second port of ITM
    # -> cavity path is then determined automatically from this
    model.add(finesse.components.Cavity("FP", model.ITM.p2.o))

    out_cav = model.run()

And then plot the results of each to show the difference:

.. jupyter-execute::

    import matplotlib.pyplot as plt
    finesse.init_plotting()

    fig = plt.figure()
    plt.semilogy(out_no_cav.x1, out_no_cav["trns"], label="No cavity tracing")
    plt.semilogy(out_cav.x1, out_cav["trns"], label="With cavity tracing")
    plt.xlabel("ETM phi [deg]")
    plt.ylabel("Transmitted power [W]")
    plt.legend();
