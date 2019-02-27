.. _components_node:

=================================================================
``finesse.components.node`` --- Objects for connecting components
=================================================================

.. automodule:: finesse.components.node
.. currentmodule:: finesse.components.node

Enums
=====

.. autoclass:: QSetMode
.. autoclass:: NodeType
.. autoclass:: NodeDirection

Classes
=======

.. autoclass:: Port
    :show-inheritance:
.. autoclass:: Node
    :show-inheritance:
.. autoclass:: MechanicalNode
    :show-inheritance:
.. autoclass:: OpticalNode
    :show-inheritance:
.. autoclass:: ElectricalNode
    :show-inheritance:

--------

``Port`` Properties
===================

.. autosummary::
    :toctree: generated/

    Port.attached_to
    Port.component
    Port.is_connected
    Port.name
    Port.nodes
    Port.number
    Port.type

``Port`` Methods
================

.. rubric:: Constructing a port

.. autosummary::
    :toctree: generated/

    Port.__init__

--------

``Node`` Properties
===================

.. autosummary::
    :toctree: generated/

    Node.component
    Node.direction
    Node.full_name
    Node.name
    Node.port_name
    Node.type

``Node`` Methods
================

.. rubric:: Constructing a node

.. autosummary::
    :toctree: generated/

    Node.__init__

--------

``MechanicalNode`` Methods
==========================

.. rubric:: Constructing a mechanical node

.. autosummary::
    :toctree: generated/

    MechanicalNode.__init__

--------

``OpticalNode`` Properties
==========================

.. autosummary::
    :toctree: generated/

    OpticalNode.attached_space
    OpticalNode.is_input
    OpticalNode.opposite
    OpticalNode.port
    OpticalNode.q
    OpticalNode.q_mode
    OpticalNode.qx
    OpticalNode.qx_mode
    OpticalNode.qy
    OpticalNode.qy_mode

``OpticalNode`` Methods
=======================

.. autosummary::
    :toctree: generated/

    OpticalNode.__init__

--------

``ElectricalNode`` Methods
==========================

.. rubric:: Constructing an electrical node

.. autosummary::
    :toctree: generated/

    ElectricalNode.__init__
