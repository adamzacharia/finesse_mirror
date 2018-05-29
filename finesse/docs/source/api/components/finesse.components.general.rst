.. _components_general:

===========================================================
``finesse.components.general`` --- Base component interface
===========================================================

.. automodule:: finesse.components.general
.. currentmodule:: finesse.components.general

Classes
=======

.. autoclass:: Connector
.. autoclass:: FrequencyGenerator

``Connector`` Properties
========================

.. autosummary::
    :toctree: generated/

    Connector.ports

``Connector`` Methods
=====================

Beam parameter tracing
----------------------

.. autosummary::
    :toctree: generated/

    Connector.ABCD

Nodes and connections
---------------------

.. autosummary::
    :toctree: generated/

    Connector.is_connected
    Connector.node

``FrequencyGenerator`` Methods
==============================

Frequency retrieval
-------------------

.. autosummary::
    :toctree: generated/

    FrequencyGenerator.getf
