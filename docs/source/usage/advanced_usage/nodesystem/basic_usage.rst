Basic usage of ports and nodes
------------------------------

All components in Finesse 3 have :class:`.Port` instances associated with them, which in turn
contain :class:`.Node` objects representing the coupling type and direction at this connection
point.

.. rubric:: Accessing ports

Ports of a component can be accessed via the component through the names that they were assigned during construction.
For example, a :class:`.Mirror` has two ports (`p1` and `p2`) which can be grabbed directly::

    from finesse.components import Mirror

    M1 = Mirror("M1")
    print(M1.p1)
    print(M2.p2)

>>> <Port M1.p1 @ [memory_address]>
>>> <Port M1.p2 @ [memory_address]>
