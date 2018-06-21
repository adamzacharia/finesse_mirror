============================================
``finesse.model`` --- Configuration handling
============================================

.. automodule:: finesse.model

Classes
=======
.. currentmodule:: finesse.model

.. autoclass:: Frequency
.. autoclass:: Model
.. autoclass:: Simulation

--------

``Frequency`` Properties
========================

.. autosummary::
    :toctree: generated/

    Frequency.f
    Frequency.index
    Frequency.name
    Frequency.order

``Frequency`` Methods
=====================

.. rubric:: Constructing a frequency object

.. autosummary::
    :toctree: generated/

    Frequency.__init__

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

.. rubric:: Constructing a model

.. autosummary::
    :toctree: generated/

    Model.__init__

.. rubric:: Adding and removing objects

.. autosummary::
    :toctree: generated/

    Model.add
    Model.remove

.. rubric:: Connecting components

.. autosummary::
    :toctree: generated/

    Model.chain
    Model.connect

.. rubric:: Building and updating

.. autosummary::
    :toctree: generated/

    Model.is_built
    Model.build
    Model.update_frequencies

.. rubric:: Finding paths

.. autosummary::
    :toctree: generated/

    Model.path
    Model.full_path

.. rubric:: Merging models

.. autosummary::
    :toctree: generated/

    Model.merge

.. rubric:: Tracing beams

See also: :mod:`finesse.beamtrace`

.. autosummary::
    :toctree: generated/

    Model.ABCD
    Model.beam_trace
    Model.beam_trace_path

.. rubric:: Creating sub-models

.. autosummary::
    :toctree: generated/

    Model.sub_model

.. rubric:: Plotting the configuration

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

.. rubric:: Indices

.. autosummary::
    :toctree: generated/

    Simulation.findex
    Simulation.field
    Simulation.nindex

.. rubric:: Executing

.. autosummary::
    :toctree: generated/

    Simulation.run