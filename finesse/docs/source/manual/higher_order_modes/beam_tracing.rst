.. include:: /defs.hrst
.. _tracing_manual:

Tracing the beam
================

In general the Gaussian beam parameter of a :math:`\M{00}` mode is changed at every optical
surface (see :ref:`abcd_manual`).  In other words, for each location inside the interferometer
where field amplitudes are to be computed a certain beam parameter has to be set for the
simulation.

A possible method to find reasonable beam parameters for every location in
the interferometer (every node in |Finesse|) is to first set only some
specific beam parameters and then derive the remaining beam parameters from
these initial ones: usually it is sensible to assume that the beam at the
input can be properly described by the (hopefully known) beam parameter of
the laser's output mode. In addition, in most cavities the light fields can
be described safely by using cavity eigenmodes.

|Finesse| 3 provides two methods for setting beam parameters at nodes, accessing
the :attr:`.OpticalNode.q` attribute and adding an instance of a :class:`.Cavity`
to a :class:`.Model` instance. These are equivalent to the ``gauss`` and ``cav``
commands, respectively, in Finesse 2 syntax. When a cavity instance is added to
a model the eigenmode of the cavity is computed (if it is stable) and all the
respective beam parameters are set on all nodes that are part of the cavity when
the tracing step is performed. The behaviour of setting node beam parameter
attributes directly is covered in more detail in :ref:`beam_param_node_usage`.

After the model has been informed of any beam parameters to set at nodes, these
are then given new/updated entries in the :attr:`.Model.last_trace` dictionary
upon a call to the beam tracing algorithm of |Finesse| 3 - :meth:`.Model.beam_trace`.
The order in which these are set are as follows:

- Each entry within the :attr:`.Model.gauss_commands` dictionary is used to set
  the ``last_trace`` entries. If the ``set_symmetric`` argument of :meth:`.Model.beam_trace`
  is left as true then another entry for the :attr:`.OpticalNode.opposite` instance is
  created in ``last_trace`` where the beam parameter is set to :math:`-q^*` where :math:`q`
  is the beam parameter set at the current node (i.e. flipping the sign of the distance to
  waist part of the beam parameter). Once these parameters are set they will not be overwritten -
  this means that beam parameters set directly at optical nodes take priority over cavity set
  nodes.
- Next the :attr:`.Cavity.source` nodes of all cavities in the model are set to the eigenmode
  of the cavity. Note that if the :attr:`.Cavity.source` was set from :attr:`.Model.gauss_commands`
  then this parameter entry will not be overwritten - the gauss command takes precedence.

