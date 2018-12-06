========================================================
``finesse.logging`` --- Custom Finesse logging utilities
========================================================

.. automodule:: finesse.logging

Classes
=======
.. currentmodule:: finesse.logging

.. autoclass:: FinesseLogger
.. autoclass:: Subsystem

Methods
=======
.. autosummary::
   :toctree: generated/

   getLogger

Variables
=========
.. autosummary::
   :toctree: generated

   logger
   OPTICS
   MECHANICS
   ELECTRONICS

--------

``FinesseLogger`` Methods
=========================

.. rubric:: Generating logs

.. autosummary::
    :toctree: generated/

    FinesseLogger.info
    FinesseLogger.debug
    FinesseLogger.warning
    FinesseLogger.error
    FinesseLogger.critical

.. rubric:: Filtering logs

.. autosummary::
    :toctree: generated/

    FinesseLogger.add_subsystem
    FinesseLogger.remove_subsystem
    FinesseLogger.set_subsystems

--------

``Subsystem`` Values
====================

.. autosummary::
    :toctree: generated/

    Subsystem.OPTICS
    Subsystem.MECHANICS
    Subsystem.ELECTRONICS
