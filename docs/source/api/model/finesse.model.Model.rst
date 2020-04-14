=======================
``finesse.model.Model``
=======================

.. currentmodule:: finesse.model

Overview
========

.. autoclass:: Model

Properties
==========

.. autosummary::
    :toctree: generated/

    Model.elements
    Model.network
    Model.optical_network
    Model.optical_nodes
    Model.mechanical_nodes
    Model.electrical_nodes
    Model.gauss_commands
    Model.f0
    Model.spatial_type
    Model.is_modal
    Model.mode_index_map
    Model.Nhoms
    Model.frequencies
    Model.source_frequencies
    Model.components
    Model.detectors
    Model.cavities
    Model.locks
    Model.is_built
    Model.beam_trace_args
    Model.last_trace
    Model.carrier_simulation
    Model.signal_simulation

Methods
=======

.. autosummary::
    :toctree: generated/

    Model.__init__
    Model.deepcopy
    Model.to_component_network
    Model.lambda0
    Model.epsilon
    Model.homs
    Model.maxtem
    Model.include_modes
    Model.select_modes
    Model.add_all_ad
    Model.phase_level
    Model.force_retrace
    Model.retrace_off
    Model.tag_node
    Model.remove
    Model.reduce_get_attr
    Model.add
    Model.parse
    Model.parse_file
    Model.parse_legacy
    Model.parse_legacy_file
    Model.merge
    Model.add_frequency
    Model.get_frequency_object
    Model.chain
    Model.connect
    Model.plot_graph
    Model.get_changing_edges_elements
    Model.unbuild
    Model.run
    Model.built
    Model.path
    Model.sub_model
    Model.component_tree
    Model.detect_mismatches
    Model.print_mismatches
    Model.create_mismatch
    Model.update_gauss
    Model.ABCD
    Model.beam_trace
    Model.utility_trace
