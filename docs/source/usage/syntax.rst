.. _syntax:
.. include:: /defs.hrst

Syntax
******

Finesse 3's `kat` syntax is similar in style to that seen in Finesse 2, however there are many
changes to the details. Here, we show the changes made in the new syntax, and example usages.

Component Definitions
~~~~~~~~~~~~~~~~~~~~~

Component definitions now mirror their Python constructor signatures. Both positional and keyword
arguments are supported. Additionally, any components which had shortened names in Finesse 2 syntax
(e.g. `m` for :kat:element:`mirror`) can now also be created via the full name of the component.
Component parameters can now also be enclosed in parentheses, to allow splitting the definition over
multiple lines. Some examples are shown below::

    # Old-style one-line definition with positional arguments
    # Mirror named "m1" with reflectivity R=0.99 and transmissivity T=0.01
    m m1 0.99 0.01

    # Mult-line definition with keyword arguments.
    # Requires brackets as delimiters. There must also be a new line after the opening '('.
    mirror m2 (
        R=0.99  # Comments are allowed anywhere
        T=0.01
    )

    mirror m3 (
        R=0.99 T=0.01  # New lines don't matter if you use parentheses
        phi=90
    )

    # Positional and keyword arguments.
    m m5 (
        1 # Positional arguments must always come before keyword arguments
        0
        Rcy=1 # keyword arguments
        Rcx=1.1
    )

Ports and Nodes
~~~~~~~~~~~~~~~

Users of Finesse 2 may have noticed that none of the example component definitions above mention
which nodes they are connected to. This is due to a reworking of the node system in Finesse 2;
components now own 'ports', which are similar to nodes in Finesse 2. These can be accessed directly
via the component, eliminating the need to give them specific names. For a full explanation, see
:ref:`ports`. Some brief examples are shown below::

    # Spaces connect directly to component's ports
    l l1 P=1
    s s1 l1.p1 m1.p1 L=1
    m m1 0.99 0.01
    s s1 m1.p2 m2.p1 L=1
    m m2 0.99 0.01

    # Detectors connect to the nodes within ports,
    # allowing the direction to detect to be specified
    pd circ m2.p1.i  # Incoming beam at port p1
    pd trans m2.p2.o  # Outgoing beam at port p2


Variables, Constants and References
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

In Finesse 2, in order to make a parameter of one component track another, a combination of `set`
and `put` commands would have to be used::

    m m1 0.99 0.01 0 n1 n2
    m m2 0.5 0.5 0 n3 n4

    set refl m1 R
    set trans m1 T
    put m2 R $refl
    put m2 T $trans

In Finesse 3, we can take references to a parameter by prefixing it with an ampersand (`&`),
transforming the above into::

    m m1 0.99 0.01
    m m2 (
        R=&m1.R
        T=&m1.T
    )

Additionally, parameters can be used in expressions, removing the need for the `func` command from
Finesse 2::

    m m2 (
        R=&m1.R * 0.5
        phi=cos(&l1.P)
    )
