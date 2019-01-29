.. _components_general:

===========================================================
``finesse.components.general`` --- Base component interface
===========================================================

.. automodule:: finesse.components.general
.. currentmodule:: finesse.components.general

Enums
=====

.. autoclass:: InteractionType

Classes
=======

.. autoclass:: Connector
    :show-inheritance:
.. autoclass:: FrequencyGenerator
    :show-inheritance:
.. autoclass:: Surface
    :show-inheritance:

--------

``Connector`` Properties
========================

.. autosummary::
    :toctree: generated/

    Connector.nodes
    Connector.electrical_nodes
    Connector.mechanical_nodes
    Connector.optical_nodes
    Connector.ports

``Connector`` Methods
=====================

.. rubric:: Constructing a connector

.. autosummary::
    :toctree: generated/

    Connector.__init__

.. rubric:: Node coupling information

.. autosummary::
    :toctree: generated/

    Connector.interaction_type

.. rubric:: Beam parameter tracing

.. autosummary::
    :toctree: generated/

    Connector.ABCD

--------

``FrequencyGenerator`` Methods
==============================

.. rubric Constructing a frequency generator

.. autosummary::
    :toctree: generated/

    FrequencyGenerator.__init__

.. rubric:: Frequency retrieval

.. autosummary::
    :toctree: generated/

    FrequencyGenerator.getf

--------

``Surface`` Properties
======================

.. autosummary::
    :toctree: generated/

    Surface.L
    Surface.phi
    Surface.R
    Surface.Rc
    Surface.Rcx
    Surface.Rcy
    Surface.T
