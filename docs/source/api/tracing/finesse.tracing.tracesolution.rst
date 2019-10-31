==============================================================================================
``finesse.tracing.tracesolution`` --- SimulationTraceSolution and UtilityTraceSolution classes
==============================================================================================

.. automodule:: finesse.tracing.tracesolution

.. currentmodule:: finesse.tracing.tracesolution

Overview
========

.. autoclass:: SimulationTraceSolution
.. autoclass:: UtilityTraceSolution

Properties
==========

.. autosummary::
    :toctree: generated/

    SimulationTraceSolution.data_qx
    SimulationTraceSolution.data_qy
    UtilityTraceSolution.data_qx
    UtilityTraceSolution.data_qy

Methods
=======

.. rubric:: Constructing a tracer output object

Note that the construction of a trace solution instance is typically an internal operation - e.g.
:meth:`.Model.beam_trace` makes and returns a :class:`SimulationTraceSolution`.

.. autosummary::
    :toctree: generated/

    SimulationTraceSolution.__init__
    UtilityTraceSolution.__init__
