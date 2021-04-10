.. _syntax:
.. include:: /defs.hrst

.. seealso:: See :ref:`migration` for a quick overview on the differences between Finesse2 and Finesse3, including a summary of syntax changes.

Kat script
==========

Finesse 3's `kat` syntax is broadly similar in style to that seen in Finesse 2, however
there are many changes to the details. Here we show the changes made in the new syntax,
along with usage examples.

Supported :ref:`elements`, :ref:`commands` and :ref:`analyses` are described in their
corresponding sections. There are also :ref:`command <kat-commandindex>`, :ref:`element
<kat-elementindex>` and :ref:`analysis <kat-analysisindex>` indices for quick reference.

.. hint::

    |Finesse| 2's :ref:`most common syntax <legacy_syntax>` is also supported via a
    legacy parser.

Components
----------

Component definitions now mirror their Python constructor signatures for the most part.
Both positional and keyword arguments are supported. Additionally, any components which
had shortened names in Finesse 2 syntax (e.g. `m` for :kat:element:`mirror`) can now
also be created via the full name of the component. For example::

    # Old-style definition with positional arguments: a mirror named "m1" with
    # reflectivity R=0.99 and transmissivity T=0.01.
    m m1 0.99 0.01

    # New-style definition with keyword arguments.
    # Note that only two of "R", "T" and "L" are required, and the third is calculated
    # from the first two. You can still specify all three, but they must all add up to
    # 1. The old "m1" and "m2" components are gone.
    mirror m2 R=0.99 T=0.01

    # You can mix positional and keyword arguments as long as they make sense. Like in
    # Python, positional arguments must always come before keyword arguments.
    m m4 1 0 Rc=[1, 1.1]  # Rcx and Rcy defined together.

Commands and analyses
---------------------

Commands such as the Finesse 2 ``maxtem`` now use *function* syntax, in the form
``command(arg1, arg2, ...)``::

    # Old-style `maxtem` command.
    maxtem 3

    # New-style `modes` command used to set `maxtem`.
    modes(maxtem=3)

    # You can specify more than just `maxtem` now, such as individual modes...
    modes([[1, 0], [0, 1], [2, 0]])

    # ...or even modes up to 10.
    modes(10, "even")

    # Whitespace and newlines don't matter inside the parentheses.
    modes(
        "even",
        10
    )

All directives that aren't named elements (components and detectors) are now functions.
Functions can contain other functions, so you can build arbitrarily nested analyses
rather than being limited to Finesse 2's single `xaxis` command::

    # Old-style xaxis command.
    xaxis m1 phi lin 0 10k 500

    # New-style xaxis function.
    xaxis(m1.phi, lin, 0, 10k, 500)

    # Nested action tree.
    parallel(
        # First sweep m1.R...
        xaxis(m1.R, lin, 0, 1, 10),
        # ...then L0.P.
        xaxis(L0.P, lin, 10, 100, 20)
    )

Ports and nodes
---------------

Users of Finesse 2 may have noticed that none of the example component definitions above
mention which nodes they are connected to. This is due to a reworking of the node system
in Finesse 2; components now own 'ports', which are similar to nodes in Finesse 2. These
can be accessed directly via the component, eliminating the need to give them specific
names. For a full explanation, see :ref:`ports`. Some brief examples are shown below::

    # Spaces connect directly to component's ports.
    l l1 P=1
    s s1 l1.p1 m1.p1 L=1
    m m1 0.99 0.01
    s s1 m1.p2 m2.p1 L=1
    m m2 0.99 0.01

    # Detectors connect to the nodes within ports, allowing the direction to detect to
    # be specified.
    pd circ m2.p1.i  # Incoming beam at port p1
    pd trans m2.p2.o  # Outgoing beam at port p2

Variables, constants and references
-----------------------------------

In Finesse 2, in order to make a parameter of one component track another, a combination
of `set` and `put` commands would have to be used::

    m m1 0.99 0.01 0 n1 n2
    m m2 0.5 0.5 0 n3 n4

    set refl m1 R
    set trans m1 T
    put m2 R $refl
    put m2 T $trans

In Finesse 3, we can take references to a parameter by prefixing it with an ampersand
(`&`), transforming the above into::

    m m1 0.99 0.01
    m m2 R=&m1.R T=&m1.T

.. seealso:: See :ref:`migration` for more an example of locking a Fabry Perot cavity in Finesse3.

Expressions
-----------

Finesse 3 introduces support for arbitrary inline expressions::

    m m2 R=0.5 T=0.5 phi=cos(2*pi)

Parameters can be used in arbitrary expressions, removing the need for the `func`
command from Finesse 2::

    m m2 R=&m1.R*0.5 T=1-&m1.R*0.5 phi=cos(&l1.P/10)

In top level kat script, expression operators cannot be surrounded by spaces; however,
this is allowed when the expression is enclosed in parentheses::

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

Functions that require multiple arguments (currently only `arctan2`) should have those
arguments separated by a comma::

    atan2(1, 0)

Keywords
--------

The following keywords exist in kat script and serve special purposes. These do not need
to be specified in quotes when used as element or function arguments::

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

    div, gouy, l, length, loss, finesse, fsr, fwhm, pole, modesep, q, g, rc, stability, s, resolution, w, w0, z, r, tau
        Cavity and beam properties.
