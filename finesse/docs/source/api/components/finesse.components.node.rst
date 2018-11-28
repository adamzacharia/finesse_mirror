.. _components_node:

=================================================================
``finesse.components.node`` --- Objects for connecting components
=================================================================

.. automodule:: finesse.components.node
.. currentmodule:: finesse.components.node

Classes
=======

.. autoclass:: QSetMode
    :show-inheritance:
.. autoclass:: NodeType
    :show-inheritance:
.. autoclass:: NodeDirection
    :show-inheritance:
.. autoclass:: Node
    :show-inheritance:
.. autoclass:: MechanicalNode
    :show-inheritance:
.. autoclass:: OpticalNode
    :show-inheritance:

``Node`` Properties
===================

.. autosummary::
    :toctree: generated/

    Node.component
    Node.name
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