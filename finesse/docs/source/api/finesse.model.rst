===========================================================
``finesse.model`` --- Configuration and Simulation Handlers
===========================================================

.. automodule:: finesse.model

Classes
=======
.. currentmodule:: finesse.model

.. autoclass:: Model
.. autoclass:: Simulation

--------

``Model`` Properties
====================

.. autosummary::
    :toctree: generated/

    Model.cavities
    Model.components
    Model.detectors
    Model.frequencies
    Model.homs
    Model.is_built
    Model.network
    Model.Nhoms
    Model.spaces

``Model`` Methods
=================

Constructing a model
--------------------

.. autosummary::
    :toctree: generated/

    Model.__init__

Adding and removing objects
---------------------------

.. autosummary::
    :toctree: generated/

    Model.add
    Model.remove

Connecting components
---------------------

.. autosummary::
    :toctree: generated/

    Model.chain
    Model.connect

Building and updating
---------------------

.. autosummary::
    :toctree: generated/

    Model.is_built
    Model.build
    Model.update_frequencies

Finding paths
-------------

.. autosummary::
    :toctree: generated/

    Model.path
    Model.full_path

Merging models
--------------

.. autosummary::
    :toctree: generated/

    Model.merge

Tracing beams
-------------

See also: :mod:`finesse.beamtrace`

.. autosummary::
    :toctree: generated/

    Model.ABCD
    Model.beam_trace
    Model.beam_trace_path

Creating sub-models
-------------------

.. autosummary::
    :toctree: generated/

    Model.sub_model

Plotting the configuration
--------------------------

.. autosummary::
    :toctree: generated/

    Model.plot_graph

--------

``Simulation`` Properties
=========================

.. autosummary::
    :toctree: generated/

    Simulation.M
    Simulation.num_equations

``Simulation`` Methods
======================

Indices
-------

.. autosummary::
    :toctree: generated/

    Simulation.findex
    Simulation.field
    Simulation.nindex

Executing
---------

.. autosummary::
    :toctree: generated/

    Simulation.run