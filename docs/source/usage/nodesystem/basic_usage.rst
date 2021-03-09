.. include:: /defs.hrst

Basic usage of ports and nodes
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

All components in |Finesse| 3 have :class:`.Port` instances associated with them, which in turn
contain :class:`.Node` objects representing the coupling type and direction at this connection
point.

Accessing ports
```````````````

Ports of a component can be accessed via the component through the names that they were assigned during construction.
For example, a :class:`.Mirror` has two ports (`p1` and `p2`) which can be grabbed directly:

What does a port contain?
`````````````````````````

In the example code below we show the main properties of a :class:`.Port` - namely its type, the
nodes that it holds and the component that it is attached to (which is always a :class:`.Space`
instance for optical connections):

Accessing nodes --- via a component
```````````````````````````````````

Nodes can be accessed directly through components or via the :class:`.Model` instance that their
owning component is associated with (see next section for details). To access all the nodes of a
component:

Accessing nodes --- via the model
`````````````````````````````````

Nodes play an important role in the :class:`.Model` class as the :attr:`.Node.full_name` property
forms the `node_type` of the underlying directed graph object (stored in :attr:`.Model.network`).
Thus, we use Node instances to report on graph data as well as perform operations on this graph -
see `the networkx DiGraph documentation
<https://networkx.github.io/documentation/stable/reference/classes/digraph.html>`_ for details on
these methods and attributes.

You can also access all the nodes of a given :class:`.NodeType` in a Model instance with (e.g. for
optical nodes):
