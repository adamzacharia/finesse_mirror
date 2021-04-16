.. include:: /defs.hrst

.. _syntax:

|Finesse| includes a built-in definition language called KatScript that provides an
alternative way to build models without using the Python :term:`API`. It is concise,
simple, and easy to use.

Supported :ref:`elements <elements>`, :ref:`commands <commands>` and :ref:`analyses
<analyses>` are described in their corresponding sections. There are also :ref:`command
<kat-commandindex>`, :ref:`element <kat-elementindex>` and :ref:`analysis
<kat-analysisindex>` indices for quick reference.

.. hint::

    KatScript in |Finesse| 3 is different to that of |Finesse| 2, however the :ref:`most
    common syntax <legacy_syntax>` is also supported via a separate legacy parser. There
    is also a :ref:`migration guide <migration>`.

Components and detectors
========================

Component and detector definitions, collectively referred to as `elements`, mirror their
Python API signatures for the most part. Both positional and keyword arguments are
supported. Elements can be referred to using either their full name or an abbreviated
short form. They are defined using syntax of the form ``element name arg1 arg2
arg3=val3 ...``::

    # Definition with positional arguments (Finesse 2 style): a mirror named "m1" with
    # reflectivity R=0.99 and transmissivity T=0.01.
    mirror m1 0.99 0.01

    # Definition with keyword arguments.
    # Note that only two of "R", "T" and "L" are required, and the third is calculated
    # from the first two. You can still specify all three, but they must all add up to
    # 1.
    mirror m2 R=0.99 T=0.01

    # You can mix positional and keyword arguments as long as they make sense. Like in
    # Python, positional arguments must always come before keyword arguments.
    mirror m4 1 0 Rc=[1, 1.1]  # Rcx and Rcy defined together.

Element definitions cannot span multiple lines. 

Most components and detectors will have alias' that can be used instead of longer names.
For example, ``m`` can be used instead of ``mirror``, or ``bs`` instead of ``beamsplitter``.

.. _function_syntax:

Commands and analyses
=====================

Commands set some special behaviour in the model. Analyses define one or more procedures
to perform on the model defined in the script. Both commands and analyses are defined
using syntax in the form ``command(arg1, arg2, ...)``::

    # Command used to set the higher order modes to simulate.
    modes(maxtem=3)

    # The `modes` command supports various different types of input. You can for example
    # specify individual modes...
    modes([[1, 0], [0, 1], [2, 0]])

    # ...or odd modes up to 9.
    modes("odd", maxtem=9)

The arguments inside the parentheses in command and analysis definitions can span across
multiple lines, and may contain comments::

    modes(
        "even",
        # Set maximum mode.
        maxtem=10
    )

Some analyses can contain other analyses; this is used for example to build a set of
nested procedures to perform on the model::

    # Xaxis function to perform a linear sweep over the value of m1.phi.
    xaxis(m1.phi, lin, 0, 10k, 500)

    # A nested action tree.
    series(
        # First sweep m1.R...
        xaxis(m1.R, lin, 0, 1, 10),
        # ...then L0.P.
        xaxis(L0.P, lin, 10, 100, 20)
    )

Ports and nodes
===============

Some components define `ports` which act as reference points in the model to which
detectors and other components may be connected or certain properties such as beam sizes
may be defined. Ports themselves contain `nodes` which provide access to the underlying
directions. For a full explanation, see :ref:`ports`. Some brief examples are shown
below::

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


Paths
=====

Elements and their attributes and parameters can be addressed elsewhere in models using
their `path`. Elements are simply referred to by their name; for example, a
:kat:element:`mirror` named `m1` has path ``m1``. Attribute and parameter paths are
formed by combining their owner's path with the attribute or parameter name, separated
by a ``.``; for example, a mirror's `phi` model parameter has path ``m1.phi``. Ports and
nodes are also addressable this way: the mirror's first port has path ``m1.p1`` and the
incoming node of that port has path ``m1.p1.i``. Commands and analyses do not have names
and can thus not be addressed this way.

Paths are mainly useful when specifying spaces, detectors and analyses. Spaces can be
used to connect components by referring to the paths of their ports::

    m m1 R=0.99 T=0.01
    m m2 R=0.99 T=0.01
    s s1 m1.p2 m2.p1 L=10  # Connect port 2 of m1 to port 1 of m2.

Detectors can "look at" a particular port or node in a model::

    l l1 P=10
    m m1 R=0.99 T=0.01
    s s1 l1.p1 m1.p1
    pd pd1 m1.p1.i  # Look at the power incident on m1 on the port 1 side
    pd pd2 m1.p2.o  # Look at the power outgoing from m1 on the port 2 side

Certain :ref:`analyses <analyses>` can sweep model parameters::

    l l1 P=1
    m m1 R=0.99 T=0.01
    m m2 R=0.99 T=0.01
    s s1 m1.p2 m2.p1 L=10
    xaxis(l1.P, lin, 0, 10, 100)  # Sweep l1's power from 0 to 10 W over 100 points.

Expressions and references
==========================

Parameter values can contain expressions::

    m m2 R=0.5 T=0.5 phi=cos(2*pi)

When used in element definitions, expressions cannot contain spaces. Spaces are allowed
when the expression is enclosed in parentheses, either inside a function or
parentheses::

    # NOT allowed:
    l l2 P=&l1.P / 10

    # Allowed:
    l l2 P=(&l1.P / 10)

    # Functions also work:
    l l2 P=cos(&l1.P / 10)

Supported operators
*******************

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

Supported expression functions
******************************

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

    arctan2(1, 0)

References
**********

Expressions in KatScript can make references to model parameters by prefixing the
parameter's address with an ampersand (``&``). This allows the value of the target model
parameter to be used inside expressions. Since expressions can themselves be the value
of other model parameters, this lets model parameters be linked::

    m m1 0.99 0.01
    m m2 R=&m1.R T=&m1.T  # m2's R and T parameters take their values from those of m1.

References can be included within larger expressions::

    l l1 P=1
    l l2 P=2*&l1.P  # Set l2's power to twice that of l1.

References can also refer to other parameters within the same element::

    m m1 R=1-&m1.T T=0.01  # Set R to ensure R + T = 1.

Model parameter values containing references (either directly or via expressions) get
updated on each step of simulations, allowing for a single axis sweep to update many
parameters indirectly. This is a powerful feature of KatScript, allowing for compact
descriptions of complex models.

Keywords
********

The following keywords exist in KatScript and serve special purposes. These do not need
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
