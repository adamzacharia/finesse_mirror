.. _migration:

.. seealso:: :ref:`recipes` for common recipes with Finesse 3.

Migrating from PyKat + Finesse 2
---------------------------------

Many of the features from PyKat have been integrated directly into Finesse 3 and in some cases,
expanded. This leads to some important difference in the usual recipes to produce an interferometer
and start modeling, which are summarized below.

Creating a model
****************

The `pykat.finesse.Kat` class has been replaced with the `finesse.Model`. Since Finesse 2 style kat
script is not the primary way to build new models now, you also have to call `parse_legacy`  to
parse Finesse 2 style scripts. For example:

.. jupyter-execute::

    from finesse import Model

    # Create the empty model.
    IFO = Model()

    # Parse some components into the model.
    IFO.parse_legacy(
        """
        l laser 2.5 0.0 0.0 input
        s s1 1 input n1
        m ITM 0.8 0.2 0.0 n1 n2
        s s2 70 n2 n3
        m ETM 0.999 1e-05 0.0 n3 n4
        xaxis ETM phi lin -95 95 1000
        """
    )

There are 2 available functions for parsing Finesse 2 style kat script: :meth:`.Model.parse_legacy`
and :meth:`.Model.parse_legacy_file`. There are also two similar functions for parsing the newer
Finesse 3 style script :meth:`.Model.parse` and :meth:`.Model.parse_file`.

.. warning:: Not all functions are supported by this legacy parser!


.. seealso:: See :ref:`legacy_syntax` for more details.

Major Syntax changes
*********************

There have been a number of syntax changes and improvements. Instead of an object's optional
attributes being defined via the `attr` command, it is now possible to define all attributes on the
object definition line, for example,

.. code-block::

    m1 ETM 5e-06 5e-05 0.0 nETM1 nETM2
    attr EMAx Rcx 25
    attr EMAx Rcy 20

can be replaced with,

.. jupyter-execute::

    ifo = Model()
    ifo.parse("""
    mirror ETM T=1e-5 L=1e-6 Rc=10
    """)

Furthermore, the new Finesse 3 syntax allows for arbitrary symbolic
expressions with references to other parameters. This removes the need for the Finesse 2 `set`, `func` and `put` which are not supported in the legacy parser. The typical locking example for the following system:

.. jupyter-execute::

    model = Model()
    model.parse_legacy("""
    # laser and EOM
    l i1 1 0 n00
    s s0_0 0 n00 n0
    mod eo1 40k 0.3 3 pm n0 n10
    s s0_1 0 n10 n1
    m m1 0.9 0.1 0 n1 n2
    s s1 1200 n2 n3
    m m2 .9 0.01 0 n3 n4

    pd1 pdh 40k 0 n1
    pd circ n2
    """)

translates from Finesse2 syntax,

.. code-block:: python

    kat.parse("""
    # set the error signal to be photodiode output (`re' stands
    # for the real part of the diode output. `re' has to be used
    # with diodes that provide a real output.
    set err pdh re
    # Perform the lock! Gain is -10 and the accuracy 10n ( = 1e-8)
    lock z $err -10 10n
    # ... and connect the feedback to the interferometer
    put* m1 phi $z

    xaxis m2 phi lin 0 100 400
    """)

into Finesse3 syntax:

.. jupyter-execute::

    model.parse("""
    lock z pdh m1.phi -10 1e-8
    xaxis(m2.phi, lin, 0, 100, 400, pre_step=run_locks())

    """)
    out = model.run()
    out.plot()

.. seealso:: See :ref:`syntax` for more details.

.. todo:: Expand documentation to include free_mass

The port and node system
************************

In Finesse 2, each node needed to be uniquely and explicitly named. This requirement has been
overcome in Finesse 3.

Components now have one or more ports. For example, a mirror has two optical ports, corresponding to
each surface. Each port then has multiple nodes. In the case of a mirror, each optical port has two
nodes, corresponding to the input and output field at each side of the mirror.

.. jupyter-execute::

    # Grab the ETM nodes.
    IFO.ETM.nodes

.. seealso:: See :ref:`ports` for more details.


Running a model
***************

Similar to PyKat, models can be run by calling the `run` method on the interferometer object. As
before, this produces an output object, which can be plotted.

.. jupyter-execute::

    out = IFO.run()

.. seealso:: See :ref:`simple_example` for more details.
