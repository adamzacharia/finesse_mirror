Migrating from PyKat + Finesse 2
---------------------------------

Many of the features from PyKat have been integrated directly into Finesse 3 and in some cases, expanded. This leads to some important difference in the usual recipes to produce an interferometer and start modeling, which are summarized below. 

Creating a model
*******************

The `pykat.finesse.Kat` class has been replaced with the `finesse.Model` and so to parse a file you would execute:

.. jupyter-execute::

    import finesse

    IFO = finesse.Model()
    IFO.parse("l laser 2.5 0.0 0.0 input")

There are 4 available files, `parse`, `parse_legacy`, `parse_file` and `parse_legacy_file`. The legacy options are for parsing Finesse 2 files.

Syntax Changes
****************
There have been a number of syntax changes and improvements. Instead of defining an object, then adding attributes though the `attr` command, it is now possible to define all attributes at the same time. 

Furthermore, the new Finesse 3 syntax allows for simple expressions and referencing other parameters. This removes the need for `set`, `func` and `put`. 

See :ref:`simple_example` for more details.