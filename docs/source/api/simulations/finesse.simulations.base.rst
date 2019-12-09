============================
``finesse.simulations.base``
============================

.. automodule:: finesse.simulations.base

.. currentmodule:: finesse.simulations.base


Overview
========

.. autoclass:: BaseSimulation
            






Properties
==========

.. autosummary::
    :toctree: generated/

        
	BaseSimulation.is_audio
	BaseSimulation.is_modal
	BaseSimulation.initial_filled
	BaseSimulation.frequency_map
	BaseSimulation.model
	BaseSimulation.nodes
	BaseSimulation.homs
	BaseSimulation.nhoms
	BaseSimulation.frequencies
	BaseSimulation.name
	BaseSimulation.num_equations


Methods
=======

.. autosummary::
    :toctree: generated/

        
	BaseSimulation.__init__
	BaseSimulation.findex
	BaseSimulation.field
	BaseSimulation.get_DC_out
	BaseSimulation.node_id
	BaseSimulation.component_edge_fill
	BaseSimulation.component_edge_get
	BaseSimulation.compute_knm
	BaseSimulation.iter_edges
	BaseSimulation.get_changing_edges
	BaseSimulation.set_lasertem_spaces_gouy_phase
	BaseSimulation.fill
	BaseSimulation.fill_rhs
	BaseSimulation.fill_qnoise_rhs
	BaseSimulation.get_frequency_object
	BaseSimulation.solve
	BaseSimulation.run