.. _components_general:

===========================================================
``finesse.components.general`` --- Base component interface
===========================================================

.. automodule:: finesse.components.general
.. currentmodule:: finesse.components.general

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

    Connector.electrical_nodes
    Connector.mechanical_nodes
    Connector.nodes
    Connector.optical_nodes
    Connector.ports

``Connector`` Methods
=====================

.. rubric:: Constructing a connector

.. autosummary::
    :toctree: generated/

    Connector.__init__

.. rubric:: Beam parameter tracing

.. autosummary::
    :toctree: generated/

    Connector.ABCD

.. rubric:: Nodes and connections

.. autosummary::
    :toctree: generated/

    Connector.is_connected
    Connector.node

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

    Surface.phi
    Surface.R
    Surface.Rc
    Surface.Rcx
    Surface.Rcy
    Surface.T
