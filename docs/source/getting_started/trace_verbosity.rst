.. include:: /defs.hrst

.. _migrate_trace::

Trace verbosity
---------------

The ``trace`` command in |Finesse| 2 provided options for printing various beam tracing and
coupling coefficient information associated with a file. On this page we will detail the
replacements (and improvements) for these options.

For a brief summary of the |Finesse| 2 ``trace`` options and how these translate into the
new features, see the table below. The descriptions of each integer, n, in terms of the
|Finesse| 2 behaviour can be found in `the old syntax reference <http://www.gwoptics.org/finesse/reference/>`_.

=======================  ========================
Old ``trace`` option, n  New |Finesse| equivalent
=======================  ========================
1                        The :attr:`.Model.homs` attribute.
2                        Print the :meth:`.ModelElement.info_parameter_table` of :class:`.Cavity` objects.
4                        See :meth:`.Model.print_mismatches`.
8                        Display the :class:`.BeamTraceSolution` via printing return of :meth:`.Model.beam_trace`.
16                       No direct equivalent yet.
32                       Use :class:`.KnmDetector` objects.
64                       Use :class:`.ModeMismatchDetector` objects.
128                      Draw the :class:`.TraceForest` via printing :attr:`.Model.trace_forest`.
=======================  ========================

We will now go into a bit more detail on each of these options, in terms of the recommended
ways to use them. For all of the following sections we will employ the example of a Fabry-Perot
Michelson interferometer with aLIGO-like geometrical parameters for the arm cavities:

.. jupyter-execute::

    import finesse

    IFO = finesse.Model()
    IFO.parse("""
    l L0 P=1
    link(L0, BS)
    bs BS

    s sy BS.p2 ITMY.p1 L=10
    m ITMY R=0.99 T=0.01 Rc=-1934
    s LY ITMY.p2 ETMY.p1 L=4k
    m ETMY R=0.99 T=0.01 Rc=2245

    s sx BS.p3 ITMX.p1 L=10
    m ITMX R=0.99 T=0.01 Rc=-1934
    s LX ITMX.p2 ETMX.p1 L=4k
    m ETMX R=0.99 T=0.01 Rc=2245

    cav cavXARM ITMX.p2
    cav cavYARM ITMY.p2
    """)

    # Ensure non-astigmatic mirrors
    IFO.ITMY.Rcy = IFO.ITMY.Rcx.ref
    IFO.ETMY.Rcy = IFO.ETMY.Rcx.ref
    IFO.ITMX.Rcy = IFO.ITMX.Rcx.ref
    IFO.ETMX.Rcy = IFO.ETMX.Rcx.ref

*Each section heading here describes the task with the old ``trace`` command equivalent in parentheses.*

Listing TEM modes used (``trace 1``)
************************************

One can simply query the modes included in a model with the :attr:`.Model.homs` property. In the case
of our example above, we have:

.. jupyter-execute::

    print(IFO.homs)

Note that the existence of the :class:`.Cavity` objects here automatically switches on the modal basis
with only the fundamental (pure Gaussian) mode modelled.

If we select additional modes via :meth:`.Model.select_modes` and print the attribute again then we
will see this reflected in the output:

.. jupyter-execute::

    IFO.select_modes(maxtem=2)
    print(IFO.homs)

.. seealso::

    :ref:`selecting_modes` for a comprehensive guide on mode selection.


Accessing cavity parameters (``trace 2``)
*****************************************

There are several ways to obtain properties of :class:`.Cavity` objects. To display a verbose
table of all the parameters (in their current state) associated with a cavity:

.. jupyter-execute::

    print(IFO.cavXARM.info_parameter_table())

In this case this displays the parameters associated with our ``cavXARM`` cavity.

For those parameters which have two values, e.g. the "waist size", the first value represents
the quantity in the *tangential* plane whilst the second value is for the *sagittal* plane.

Accessing the actual values, rather than displaying them, is as simple as "calling" the relevant
property of the :class:`.Cavity` class. For example, if we want to get the eigenmode of ``cavYARM`` in
the tangential plane and do something with the value (e.g. access the wavefront RoC of this mode), we
can do:

.. jupyter-execute::

    qx_yarm = IFO.cavYARM.qx
    # Do something the the BeamParam qx_yarm, e.g. get the RoC of the wavefront
    print(qx_yarm.Rc)


.. note::

    To obtain any of the parameters of the cavity during a simulation, use the :class:`.CavityPropertyDetector`.


Current mode mismatch parameters (``trace 4``)
**********************************************

Printing the current mode mismatch state (see :meth:`.BeamParam.mismatch` for a description
of the figure-of-merit mismatch quantity used) of a model is simple:

.. jupyter-execute::

    IFO.print_mismatches()

Of course, this gives an empty table for this example currently as both arm cavities are
equivalent in terms of geometric parameters and the interferometer is symmetric. For illustration,
we can alter one of these cavities temporarily to show the resulting mode mismatch that then occurs
at the central beam splitter (where the trace trees intersect):

.. jupyter-execute::

    from finesse.utilities import changed_params

    # Temporarily change the RoC of ITMY using a context manager
    with changed_params({IFO.ITMY.Rcx: -2000}):
        IFO.print_mismatches()

If you want to access the actual mismatch values themselves, you can use :meth:`.Model.detect_mismatches`.
For example, we can access just the mismatch for the coupling ``BS.p1.i -> BS.p2.o`` with:

.. jupyter-execute::

    with changed_params({IFO.spaces.LX.L: 4100}):
        mismatches = IFO.detect_mismatches()
        print(mismatches[(IFO.BS.p1.i, IFO.BS.p2.o)])

As you can see, this returns a dictionary of the mismatch values for this node coupling in both the tangential (x)
and sagittal (y) planes.


Beam parameters for every node (``trace 8``)
********************************************

Displaying the values for the beam parameters at each node can be done via printing the :class:`.BeamTraceSolution`
object --- which is returned when performing a :meth:`.Model.beam_trace` and is also stored in the :attr:`.Model.last_trace`
attribute.

Again, using our example:

.. jupyter-execute::

    # Execute a beam trace using current model state
    trace = IFO.beam_trace()
    # Draw the trace solution in a forest format
    print(trace)

The order in which these solution trees are displayed corresponds exactly to the order in which the beam traces
were performed on the model. The :class:`.TraceDependency` object associated with each trace tree is printed
above the tree.
