.. _updating_params:
.. include:: /defs.hrst

Updating Model Parameters
==========================

A common |Finesse| recipe is to produce a model out of katscript, run the simulation and then update some parameters and re-run the simulation.

The independent variable
-------------------------
Usually, in each simulation there is a single independent variable which is scanned using :kat:analysis:`xaxis`. This axis would then typically be the xaxis in your plots.

Components
-----------
The optics are available by their name on the :class:`.Model` object. Parameters can be directly updated in the simulation.

See the :class:`.components.mirror.Mirror` documentation for a full list of methods.

Spaces
-------
Spaces are not available on the :class:`.Model` name-space by default, to prevent name-space pollution. However, they can be updated quite easily from the :attr:`.Model.elements` dictionary.
