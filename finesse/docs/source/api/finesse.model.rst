============================================
``finesse.model`` --- Configuration handling
============================================

.. automodule:: finesse.model

Classes
=======
.. currentmodule:: finesse.model

.. autoclass:: Frequency
.. autoclass:: Model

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

.. rubric:: Directed graph accessors

Attributes for retrieving properties related to the directed graph stored
in the model. These include a reference to the graph object itself (see
:attr:`Model.network`) as well as fields storing the different :class:`.NodeType`
node instances contained within this graph (e.g. :attr:`Model.optical_nodes`).

.. autosummary::
    :toctree: generated/

    Model.electrical_nodes
    Model.mechanical_nodes
    Model.network
    Model.optical_nodes

.. rubric:: Stored components, detectors and probes

Fields for accessing the various components that a model consists of.

.. autosummary::
    :toctree: generated/

    Model.cavities
    Model.components
    Model.detectors
    Model.spaces

.. rubric:: Physical properties

Properties related to the physical state of the model, including higher-order-mode
content and the frequencies present.

.. autosummary::
    :toctree: generated/

    Model.frequencies
    Model.homs
    Model.Nhoms

.. rubric:: State of the model

Use these attributes to check a model's state.

.. autosummary::
    :toctree: generated/

    Model.is_built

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
