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
script is not the primary way to build new models now, you also have to call `parse_legacy` instead
of just `parse`:


There are 4 available functions for parsing: `parse`, `parse_legacy`, `parse_file` and
`parse_legacy_file`. The legacy options are for parsing Finesse 2 files.

Syntax changes
**************

There have been a number of syntax changes and improvements. Instead of an object's optional
attributes being defined via the `attr` command, it is now possible to define all attributes on the
object definition line; furthermore, the new Finesse 3 syntax allows for arbitrary symbolic
expressions with references to other parameters. This removes the need for the Finesse 2 `set`,
`func` and `put` commands.

.. seealso:: See :ref:`syntax` for more details.

The port and node system
************************

In Finesse 2, each node needed to be uniquely and explicitly named. This requirement has been
overcome in Finesse 3.

Components now have one or more ports. For example, a mirror has two optical ports, corresponding to
each surface. Each port then has multiple nodes. In the case of a mirror, each optical port has two
nodes, corresponding to the input and output field at each side of the mirror.


.. seealso:: See :ref:`ports` for more details.


Running a model
***************

Similar to PyKat, models can be run by calling the `run` method on the interferometer object. As
before, this produces an output object, which can be plotted.


.. seealso:: See :ref:`simple_example` for more details.
