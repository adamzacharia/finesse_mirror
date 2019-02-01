The Port and Node System
========================

TODO some introductory text

Basic usage of ports and nodes
------------------------------


Setting beam parameters at optical nodes
----------------------------------------

All instances of an :class:`.OpticalNode` in Finesse 3 have associated beam parameters
which are referenced through the :class:`.Model` object that the nodes belong to. To set
the beam parameter at a given optical node in the model simply requires accessing the
:attr:`.OpticalNode.q` attribute and assigning either a complex number or an instance
of :class:`.BeamParam` to it. An example is given below where ``L0`` is a :class:`.Laser`
instance already owned by the model::

    # set both qx and qy of the output node of L0 using a complex number
    model.L0.n1.o.q = -0.8 + 1.4j
    # set the q value of the same node using a BeamParam instance directly
    model.L0.n1.o.q = BeamParam(q=(-0.5 + 1j))

When assigning a beam parameter in this way, the :meth:`.Model.set_q_at` method is called
on the node and an entry in the :attr:`.Model.gauss_commands` dictionary is created for
this node and its associated beam parameter. These values are then used when performing
beam tracing on the model.

One can also call :meth:`.Model.set_q_at` directly to set the beam parameter at a node,
the equivalent code to the above case would then be::

    model.set_q_at(model.L0.n1.o, BeamParam(q=(-0.5 + 1j)), direction="both")

where ``direction="both"`` means that both the tangential and sagittal plane parameters
are set to the specified value - ``direction`` can be set to 'x' or 'y' to just set
one of these two planes, respectively.
