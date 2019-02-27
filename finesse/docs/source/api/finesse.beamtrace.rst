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
.. autoclass:: TracerOut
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

    Tracer.run

--------

``TracerOut`` Properties
========================

.. autosummary::
    :toctree: generated/

    TracerOut.data_qx
    TracerOut.data_qy

``TracerOut`` Methods
=====================

.. rubric:: Constructing a tracer output object

.. autosummary::
    :toctree: generated/

    TracerOut.__init__

.. rubric:: Modifying a tracer output

.. autosummary::
    :toctree: generated/

    TracerOut.clear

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
