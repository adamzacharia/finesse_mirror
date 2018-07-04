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
.. autoclass:: Node
    :show-inheritance:
.. autoclass:: Nodes
    :show-inheritance:

``Node`` Properties
===================

.. autosummary::
    :toctree: generated/

    Node.attached_space
    Node.component
    Node.is_input
    Node.name
    Node.port
    Node.q
    Node.qx
    Node.qy
    Node.qx_mode
    Node.qy_mode

``Node`` Methods
================

.. rubric:: Constructing a node

.. autosummary::
    :toctree: generated/

    Node.__init__

``Nodes`` Methods
=================

.. rubric:: Constructing a nodes container

.. autosummary::
    :toctree: generated/

    Nodes.__init__

.. rubric:: Obtaining the node contents

.. autosummary::
    :toctree: generated/

    Nodes.values
