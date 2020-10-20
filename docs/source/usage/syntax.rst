.. _syntax:
.. include:: /defs.hrst

Syntax
======

Finesse 3's `kat` syntax is similar in style to that seen in Finesse 2, however there are many
changes to the details. Here, we show the changes made in the new syntax, and usage examples.

Component Definitions
---------------------

Component definitions now mirror their Python constructor signatures. Both positional and keyword
arguments are supported. Additionally, any components which had shortened names in Finesse 2 syntax
(e.g. `m` for :kat:element:`mirror`) can now also be created via the full name of the component.
Component parameters can now also be enclosed in parentheses, to allow splitting the definition over
multiple lines. Some examples are shown below::

    # Old-style one-line definition with positional arguments: a mirror named "m1" with
    # reflectivity R=0.99 and transmissivity T=0.01.
    m m1 0.99 0.01

    # Multi-line definition with keyword arguments.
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
    m m4 (
        1  # Positional arguments must always come before keyword arguments
        0
        Rc=[1, 1.1]  # Rcx and Rcy defined together.
    )

When used, the opening parenthesis **must** be followed by a new line. For example, the following
syntax is **not** allowed::

    mirror m5 (R=0.99 T=0.01 phi=90)  # This is NOT allowed!

Ports and Nodes
---------------

Users of Finesse 2 may have noticed that none of the example component definitions above mention
which nodes they are connected to. This is due to a reworking of the node system in Finesse 2;
components now own 'ports', which are similar to nodes in Finesse 2. These can be accessed directly
via the component, eliminating the need to give them specific names. For a full explanation, see
:ref:`ports`. Some brief examples are shown below::

    # Spaces connect directly to component's ports.
    l l1 P=1
    s s1 l1.p1 m1.p1 L=1
    m m1 0.99 0.01
    s s1 m1.p2 m2.p1 L=1
    m m2 0.99 0.01

    # Detectors connect to the nodes within ports, allowing the direction to detect to be
    # specified.
    pd circ m2.p1.i  # Incoming beam at port p1
    pd trans m2.p2.o  # Outgoing beam at port p2

Variables, Constants and References
-----------------------------------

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

Expressions
-----------

Finesse 3 introduces support for arbitrary inline expressions::

    m m2 (
        R=0.5
        T=0.5
        phi=cos(2*pi)
    )

Parameters can be used in arbitrary expressions, removing the need for the `func` command from
Finesse 2::

    m m2 (
        R=&m1.R*0.5
        T=1-&m1.R*0.5
        phi=cos(&l1.P/10)
    )

In top level kat script, expression operators cannot be surrounded by spaces; however, this is
allowed when the expression is enclosed in parentheses::

    # NOT allowed:
    l l2 P=&l1.P / 10

    # Allowed:
    l l2 P=(&l1.P / 10)

    # Functions also work:
    l l2 P=cos(&l1.P / 10)

The following operators are supported:

========  ==============
Operator  Description
========  ==============
``+``     Addition
``-``     Subtraction
``*``     Multiplication
``/``     Division
``//``    Floor division
``**``    Exponentiation
========  ==============

The following mathematical functions are supported:

===========  =========================
Function     Description
===========  =========================
``abs``      Absolute value
``neg``      Negation
``pos``      Positive
``conj``     Conjugate
``real``     Real part
``imag``     Imaginary part
``exp``      Exponential
``sin``      Sine
``arcsin``   Arcsine
``cos``      Cosine
``arccos``   Arccosine
``tan``      Tangent
``arctan2``  (Two-argument) arctangent
``sqrt``     Square root
``radians``  Degrees to radians
``degrees``  Radians to degrees
===========  =========================

Keywords
--------

The following keywords exist in kat script and serve special purposes. They cannot be used
elsewhere, such as for component names:

    none
        Used to represent null.

    even, odd, x, y, off
        Used to represent higher order mode sets.

    lin, log
        Used to represent scales.

    am, pm
        Used to represent modulation types.

    lowpass, highpass, bandpass, bandstop
        Used to represent filter types.
