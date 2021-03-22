.. include:: /defs.hrst

The kat script parser
---------------------

The kat script parser converts kat script from text files or the user's shell into
Finesse objects like models, components and detectors. It is a large and somewhat
complicated subpackage of |Finesse| 3. This section outlines its main functions and
organisation.

Introduction
************

Starting from a text file, the parser has to create corresponding built-in Python and
:mod:`.finesse` objects.

All kat scripts define the items for a single model. The commands within the script can
represent elements such as ``mirror``, detectors such as ``pd``, functions such as
``maxtem``, analyses such as ``xaxis``, or comments and whitespace. Commands themselves
may also contain expressions, and expressions may contain symbols. The parser has to
handle all of these types of syntax.

Parsing kat script is more complicated than many other typical small
application-specific languages due to the nature of the script and the way in which it
is typically used. Kat script is a `declarative
<https://en.wikipedia.org/wiki/Declarative_programming>`__ language, meaning that the
order in which commands are defined should not influence the results; yet, because it
has to create objects in Python - an `imperative
<https://en.wikipedia.org/wiki/Imperative_programming>`__ language - the parser must
figure out the correct order in which to create commands and expressions that might rely
on those defined elsewhere. Another issue to handle arises from the requirement to be
able to regenerate kat script from a parsed model in a similar form to the original
script that built the model. This need arises from the way that Finesse is typically
used when building "base" scripts to represent gravitational wave detectors at their
operating points. The process of constructing such scripts involves optimising
particular aspects of the script sequentially, so the outputs from analyses are used to
update the script before another aspect is optimised. The final script is then the form
that is shared with end users who can then use the optimised script to study a
particular behaviour of the interferometer at the operating point.

Kat script grammar
~~~~~~~~~~~~~~~~~~

Kat script is a simple declarative grammar supporting statements and arguments. Defined
using `PEG syntax <https://en.wikipedia.org/wiki/Parsing_expression_grammar>`__, its
grammar rules can be approximated by the following::

    start                   ← (script_line+ ENDMARKER) / ENDMARKER
    script_line             ← (statement NEWLINE) / NEWLINE
    statement               ← element / function
    element                 ← (NAME empty+ NAME empty+ element_params) / (NAME empty+ NAME)
    element_params          ← (element_value_list empty+ element_key_value_list)
                              / element_value_list
                              / element_key_value_list
    element_value_list      ← (positional_value empty+ element_value_list)
                              / positional_value
    element_key_value_list  ← (element_key_value_list empty+ element_key_value_list) / key_value
    function                ← (NAME '(' function_params? ')')
    function_params         ← (function_value_list empty* ',' empty* function_key_value_list)
                              / function_value_list
                              / function_key_value_list
    function_value_list     ← (positional_value empty* ',' empty* function_value_list)
                              / positional_value
    function_key_value_list ← (function_key_value_list empty* ',' empty* function_key_value_list)
                              / key_value
    positional_value        ← value !'='
    value                   ← expr / function / array / NONE / BOOLEAN / STRING
    key_value               ← NAME '=' value
    expr                    ← (expr empty* ('+' / '-') empty* expr1) / expr1
    expr1                   ← (expr1 empty* ('*' / '/' / '//') empty* expr2) / expr2
    expr2                   ← (('+' / '-') expr2) / expr3
    expr3                   ← (expr4 empty* '**' empty* expr2) / expr4
    expr4                   ← ('(' expr ')') / function / array / NUMBER / NAME / REFERENCE
    array                   ← '[' empty* array_values? empty* ']'
    array_values            ← (array_value (empty* ',' empty* array_values)*)
    array_value             ← expr / array / NONE / NUMBER / NAME / BOOLEAN / REFERENCE / STRING
    empty                   ← WHITESPACE / COMMENT / NEWLINE

The above is not an exact definition of kat script; the real grammar is more complicated
due to the way in which whitespace and errors are handled. It is sufficient however for
the purpose of outlining the key rules.

The parsing toolchain
~~~~~~~~~~~~~~~~~~~~~

.. note:: Terminology

    While the process of converting some script into machine code is typically called
    "parsing", parsing is strictly just one part of the toolchain. A typical "parser"
    system is actually made up of a `tokeniser`, a `parser` and a `compiler`. The
    |Finesse| 3 parser is no different.

Parsing starts with the tokeniser, which converts raw characters into particular token
types such as `NAME`, `STRING`, `NUMBER`, `COMMENT`, etc.

Because it must be possible to regenerate kat script including comments and whitespace
from a parsed Finesse model, the parsing process produces a `concrete` syntax tree
rather than an abstract syntax tree as is more typical. The tokeniser therefore does not
ignore any token types, and the parser produces productions containing whitespace and
comment tokens.

In the documentation below, tokens of a particular type are referred to using uppercase,
such as ``NUMBER`` to distinguish them from parsed productions such as ``expr``
(expression).

Tokeniser *********

The available kat script token types are defined in ``src/finesse/script/tokens.py``
using regular expressions. Text may match multiple token types, but the order in which
they are defined in the overall regular expression that is built from the individual
token expressions in ``src/finesse/script/tokens.py`` determines the matching priority.

``NUMBER`` ~~~~~~~~~~

Numbers may be integer, float, imaginary, scientific, and may contain SI prefices such
as `k`. Scientific forms cannot also use SI prefices. Number tokens are *not* tokenised
with signs. Such `unary` operators are parsed together with tokens into functions in the
parsing stage. Similarly, complex numbers are actually represented by two tokens (the
real and imaginary parts) and a binary operator (``+`` or ``-``), built by the parser
into functions.

Parser
******

The parser reads the token stream until exhausted and attempts to reduce them to
`productions`, which are containers representing particular rules in kat script grammar.
The kat script parser implementation is a so-called `packrat` parser, using recursive
descent to perform unlimited lookahead, in contrast to e.g. `LALR(1)` parsers that can
only look at the next character to decide which production to use to reduce the current
tokens. This algorithm uses potentially unlimited memory but is guaranteed to run in
linear time due to the use of caching. In practice memory use is limited by the input
script size and kat script grammar, which are both typically small with respect to
available memory on modern computers. Packrat parsers also provide other advantages over
LALR(1) such as the ability to handle left-recursive rules.

The first parser rule searches for *all* tokens followed by an ``ENDMARKER``. The
``ENDMARKER`` is a special token yielded by the tokeniser to indicate the end of the
file, and there should only be one, which indicates the parsing should stop. Within the
tokens it sees, the parser then looks for *lines* (groups of tokens ending with a
``NEWLINE``) containing ``statement`` productions, which can themselves be either
``element`` or ``function`` productions that accept one or more arguments. These
productions accept the same types of arguments but differ in the way they require them
to be delimited: in the case of ``element`` arguments, the delimiters are spaces (on a
single line), whereas for function arguments the delimiters are ``COMMA`` (and
whitespace and newlines are optional).

Arguments can be numbers, null, booleans, expressions, references and strings.
Expressions can be arbitrarily nested and take more care to parse in a way that obeys
operator precedence; multiple rules are therefore required.

Containers
~~~~~~~~~~

Some grammar rules in the parser have equivalent `containers`, which are objects that
hold the tokens that represent the relevant production. Rules without equivalent
containers usually provide data to a higher order rule that has a container. These
containers are primarily used by the compiler but also for error handling, so they
inherit from :class:`.TokenContainer` which defines some useful attributes and
properties for figuring out where in the input the production appears. There are also
:class:`.ArgumentContainer` and :class:`.ExtraTokenContainer` mixins which containers
can inherit to conveniently add support for additional types of data. The attributes
these mixins define are also recognised and supported by the compiler, so
container-specific rules in the compiler are mostly not needed.

Arrays
~~~~~~

Arrays are sequences of numbers, expressions, strings, or other arrays. This data
structure is provided to allow such sequences to be passed to elements and commands.
There can be some special behaviour depending on the location in which the array
appears. Stand-alone array arguments are passed as :py:class:`lists <list>`, but arrays
embedded inside expressions are converted to :class:`ndarrays <numpy.ndarray>` so as to
support element-wise operations such as ``2 * [1, 2]``. This context-specific behaviour
is employed so that lists of strings can be passed to e.g. plot commands in kat script
without having these converted to ``ndarray``, which are most suited to containing
numbers.

Note that in order to support the default ``list`` type behaviour for arrays not used in
expressions, the ``array`` rule has to come before ``expr`` in rules that can match both
productions (otherwise all arrays regardless of contents will be converted to
:class:`numpy.ndarray`).

Error handling
~~~~~~~~~~~~~~

Error handling in the parser is not "free". Due to the nature of the recursive descent
algorithm, if the syntax is incorrect the parser will back-track to the last successful
production and try the next rule. If all available alternative rules are exhausted, only
then would a syntax error normally be raised. This normally leads to unhelpful error
messages, without any indication as to the syntax that actually caused the error,
because the parser back-tracked all the way to the first rule. It is therefore also
important to build a number of special rules into the grammar that match common error
conditions, which can then trigger more useful error messages.

Handled errors usually raise a :class:`.KatScriptError`, which uses the provided error
item (a token or container) and the original script to figure out where to determine
where in the script the error(s) ocurred. Depending on how Finesse is being run, these
error locations may be shown with markers or in a special colour. Here is an example of
an error message:

.. jupyter-execute::

    from finesse.script import parse

    # NOTE: we have to catch the error thrown by the parser here so that the
    # documentation builds. In practice, the try/catch below is not needed.
    try:
        parse("laser l1 P=1 freq=1M")  # "freq" is not a valid argument.
    except Exception as err:
        print(err)

Compiler
********

*This section frequently shows the results of building kat script into graphs, so we'll
define a convenience function to let us see them:*

.. jupyter-execute::

    import matplotlib.pyplot as plt
    from finesse.script.compiler import KatCompiler
    from finesse.plotting import plot_graph

    def plot_and_show(script, **kwargs):
        """Compile script and show the syntax graph."""
        compiler = KatCompiler()
        compiler.compile(script, **kwargs)
        # Plot the graph, colouring nodes by their type.
        plot_graph(
            compiler.graph,
            layout="planar",
            node_labels=False,  # Reduce clutter.
            node_attrs=True,
            edge_attrs=True,
            attr_font_size=12,
            edge_font_size=8,
            ax=plt.figure(figsize=(12, 16)).gca(),
            node_color_key=lambda node, data: data["type"]
        )

The compiler's job is to take the parsed productions and turn them into a :class:`model
<.Model>` and :class:`elements <.ModelElement>` containing the relevant parameter values
and references. There are three sub-steps to compilation: *filling*, *resolving* and
*building*. These all involve writing to or reading from a graph that gets constructed
to represent the kat script's syntax.

Filling
~~~~~~~

The filler matches different types of production yielded from the parsing step and
creates corresponding nodes in the graph. Productions that support arguments have these
arguments recursively filled as well, and edges of type ``ARGUMENT`` are drawn to each
from the owning node.

As mentioned in the introduction, a *concrete* syntax tree is constructed because
Finesse cannot ignore (and therefore must parse) whitespace, comments and other
meta-tokens so that it can still reconstruct something resembling the original kat
script later. In practice, the tokens stored in the container parsed from a particular
part of the kat script are stored as node attributes. All containers have a primary
token, which is stored as the field ``token``. Named containers (elements and functions)
also store a ``name_token`` field, and extra characters such as the ``=`` of a keyword
parameter are stored in ``extra_tokens``.

After filling, the graph is strictly a `tree
<https://en.wikipedia.org/wiki/Tree_(graph_theory)>`__ because references between
parameters of different elements have not yet been resolved. Everything descends from
the ``ROOT`` node, which represents the model:

.. jupyter-execute::

    # Filled tree for a model containing a simple reference.
    plot_and_show(
        """
        l l1 P=(1/2)*&l2.P
        l l2 P=1
        """,
        resolve=False,
        build=False,
    )

Resolving
~~~~~~~~~

The resolver takes the graph and draws edges between dependencies created by references,
i.e. arguments containing tokens of type ``NAME`` or ``REFERENCE``. It also performs
some sanity checks on the graph, such as to check for invalid components, duplicate
commands, and cycles between references (i.e. that which would be created by e.g. ``m m1
R=&m2.R T=0`` and ``m m2 R=&m1.R T=0``).

After resolving, the graph looks something like this:

.. jupyter-execute::

    # Resolved graph for a model containing a simple reference.
    plot_and_show(
        """
        l l1 P=(1/2)*&l2.P
        l l2 P=1
        """,
        resolve=True,
        build=False,
    )

Note that the `&l2.P` node is now connected to ``l2`` by a ``DEPENDENCY`` edge. The
``&l2.P`` node is the first statement (``l l1 P=0.5*&l2.P``)'s first argument (``P``)'s
second argument. As a reference, this parameter depends on ``l2`` existing by the time
it is being compiled, so an edge is drawn to the target to represen this dependency. We
don't draw an edge to the target parameter node (``P``) itself because the target
parameter is created at the same time as its owning element anyway (this however doesn't
give us a way to handle references between parameters of the same element, but we'll get
to that in the `build` step).

The resolver also figures out the correct order in which the elements must be built
given the dependencies created by references. If you look closely at the ``ARGUMENT``
edges from the root node, you will see that the ``order`` attribute has changed since
the filling step. This is because ``l1`` depends on ``l2`` (via its ``P=0.5*&l2.P``
argument) even though ``l1`` was defined earlier in the script.

Building
~~~~~~~~

The builder starts at the root of the resolved graph and recursively follows each
argument in order, building everything into relevant objects. It's in this step that the
model is created (if one wasn't provided), each element node is built into a relevant
:class:`.ModelElement`. Arguments are passed to the :class:`.ModelElement` constructors.
Statement-level functions behave similarly, with the arguments being passed to a
function instead of a model element.

The graph is used to determine whether a given expression can be eagerly evaluated.
Eager evaluation is possible for any expression node that represents a closed branch of
the graph, i.e. one without nested references. Such expressions are evaluated at compile
time, and only the resulting value is passed to the Python object or function. Compound
expressions containing references have only the closed sub-branches eagerly evaluated.
As an example, take the graph shown in the previous section. The expression for the
``P`` parameter, ``(1/2)*&l2.P``, contains two top level clauses: ``(1/2)`` and
``&l2.P``. The latter is a reference and must be left unevaluated at parse time, but the
former can be evaluated immediately. The builder therefore converts this expression to
``0.5*&l2.P`` before it gets passed to :meth:`.Laser.__init__`.

The final step in building is handling `self-references`, which are parameters that
reference another parameter in the same component. Such references create cycles in the
graph during the resolving step, but these are intentionally ignored at that time. These
references cannot be resolved in a single pass because element parameters are only
created when the element itself is created, via its ``__init__`` method, and that method
requires initial values for the parameters. Instead, parameters that contain
self-references are built with an initial value set to a :class:`.Resolving` symbol,
which, if evaluated (e.g. by code running in an element's ``__init__``), will throw an
error. Once a component gets built, any parameters with :class:`.Resolving` symbols then
are fully resolved by calling the relevant build routine once again. This time, because
the target parameters now exist (because the element was since created), it is possible
to make real references to them using Finesse symbols.

The conversion between parsed, resolved arguments and Finesse objects is handled by
:class:`.KatSpec`, which contains a series of :class:`.BaseAdapter` instances
representing the available statements. This way, only the language constructs need to be
hard-coded into the parser stack and the available commands, elements and analyses can
be changed, e.g. to register a custom component.

Continuing with the example used so far, shown below is the result of the build step.
Since this is also the last step in the parsing process, this is also what gets returned
to the user.

.. jupyter-execute::

    from finesse.script.compiler import KatCompiler

    compiler = KatCompiler()
    model = compiler.compile(
        """
        l l1 P=(1/2)*&l2.P
        l l2 P=1
        """
    )
    repr(model)

The :class:`.Model` contains the relevant items:

.. jupyter-execute::

    print(model.info())
