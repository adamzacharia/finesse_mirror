.. _migration:

.. seealso:: :ref:`recipes` for common recipes with Finesse 3.

Migrating from PyKat + Finesse 2
---------------------------------

Many of the features from PyKat have been integrated directly into Finesse 3 and in some cases, expanded. This leads to some important difference in the usual recipes to produce an interferometer and start modeling, which are summarized below. 

Creating a model
*******************

The `pykat.finesse.Kat` class has been replaced with the `finesse.Model` and so to parse a file you would execute:

.. jupyter-execute::

    import finesse

    IFO = finesse.Model()
    IFO.parse_legacy("l laser 2.5 0.0 0.0 input")

There are 4 available functions for parsing: `parse`, `parse_legacy`, `parse_file` and `parse_legacy_file`. The legacy options are for parsing Finesse 2 files.

Syntax Changes
****************
There have been a number of syntax changes and improvements. Instead of defining an object, then adding attributes though the `attr` command, it is now possible to define all attributes at the same time. 

Furthermore, the new Finesse 3 syntax allows for simple expressions and referencing other parameters. This removes the need for `set`, `func` and `put`. Of course, it is still possible to use these through the legacy parser.

.. seealso:: See :ref:`syntax` for more details.

The Port and Node System
**************************
In Finesse 2, each node needed to be uniquely and explicitly named. This requirement has been overcome in Finesse 3.

Components now have one or more ports. For example, a mirror would have two optical ports, corresponding to each surface. Each port then has multiple nodes. In the case of a mirror, each optical port has two nodes, corresponding to the input and output field at each side of the mirror. 

.. jupyter-execute::
    
	IFO.parse_legacy("s s1 1 input n1")
	IFO.parse_legacy("m ITM 0.8 0.2 0.0 n1 n2")
	IFO.parse_legacy("s s2 70 n2 n3")
	IFO.parse_legacy("m ETM 0.999 1e-05 0.0 n3 n4")
    IFO.ETM.nodes

.. seealso:: See :ref:`ports` for more details.


Running a Model
******************
Similar to PyKat, models can be run by calling the `.run()` method on the interferometer object. As before, this produces an output object, which can be plotted. 

.. jupyter-execute::
    
	IFO.parse_legacy("xaxis ETM phi lin -95 95 1000")
	out = IFO.run()

.. seealso:: See :ref:`simple_example` for more details.