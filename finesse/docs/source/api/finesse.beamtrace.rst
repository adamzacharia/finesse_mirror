============================================
``finesse.beamtrace`` --- Beam tracing tools
============================================

.. automodule:: finesse.beamtrace

.. currentmodule:: finesse.beamtrace

Enums
=====

.. autoclass:: TraceType

Classes
=======

.. autoclass:: Tracer
.. autoclass:: BeamTrace

--------

``Tracer`` Methods
==================

.. rubric:: Constructing a tracer object

.. autosummary::
    :toctree: generated/

    Tracer.__init__

.. rubric:: Executing/modifying a trace

.. autosummary::
    :toctree: generated/

    Tracer.clear
    Tracer.run

--------

``Beam Trace`` Methods
======================

.. rubric:: Constructing a beamtrace object

.. autosummary::
    :toctree: generated/

    BeamTrace.__init__

.. rubric:: Outputs of the trace

.. autosummary::
    :toctree: generated/

    BeamTrace.plot
    BeamTrace.print
