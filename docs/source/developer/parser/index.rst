.. include:: /defs.hrst

The kat script parser
---------------------

The kat script parser converts kat script from text files or the user's shell into Finesse objects
like models, components and detectors. It is a large and somewhat complicated subpackage of
|Finesse| 3. This section outlines its main functions and organisation.

Introduction
************

Starting from a text file, the parser has to create corresponding built-in Python and
:mod:`.finesse` objects.

All kat scripts define the items for a single model. The commands within the script can represent
elements such as ``mirror``, detectors such as ``pd``, functions such as ``maxtem``, analyses such
as ``xaxis``, or comments and whitespace. Commands themselves may also contain expressions, and
expressions may contain symbols. The parser has to handle all of these types of syntax.

Parsing kat script is more complicated than many other typical small application-specific languages
due to the nature of the script and the way in which it is typically used. Kat script is a
`declarative <https://en.wikipedia.org/wiki/Declarative_programming>`__ language, meaning that the
order in which commands are defined should not influence the results; yet, because it has to create
objects in Python - an `imperative <https://en.wikipedia.org/wiki/Imperative_programming>`__
language - the parser must figure out the correct order in which to create commands and expressions
that might rely on those defined elsewhere. Another issue to handle arises from the requirement to
be able to regenerate kat script from a parsed model in a similar form to the original script that
built the model. This need arises from the way that Finesse is typically used when building "base"
scripts to represent gravitational wave detectors at their operating points. The process of
constructing such scripts involves optimising particular aspects of the script sequentially, so the
outputs from analyses are used to update the script before another aspect is optimised. The final
script is then the form that is shared with end users who can then use the optimised script to study
a particular behaviour of the interferometer at the operating point.

Kat script grammar
~~~~~~~~~~~~~~~~~~

Kat script is a simple declarative grammar supporting statements and arguments. Defined using `PEG
syntax <https://en.wikipedia.org/wiki/Parsing_expression_grammar>`__, its grammar rules can be
approximated by the following::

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
    expr4                   ← ('(' expr ')') / function / NUMBER / NAME / REFERENCE
    array                   ← '[' empty* array_values? empty* ']'
    array_values            ← (array_value (empty* ',' empty* array_values)*)
    array_value             ← expr / array / NONE / NUMBER / NAME / BOOLEAN / REFERENCE / STRING
    empty                   ← WHITESPACE / COMMENT / NEWLINE

The above is not an exact definition of kat script; the real grammar is more complicated due to the
way in which whitespace and errors are handled. It is sufficient however for the purpose of
outlining the key rules.

The parsing toolchain
~~~~~~~~~~~~~~~~~~~~~

.. note:: Terminology

    While the process of converting some script into machine code is typically called "parsing",
    parsing is strictly just one part of the toolchain. A typical "parser" system is actually made
    up of a `tokeniser`, a `parser` and a `compiler`. The |Finesse| 3 parser is no different.

Parsing starts with the tokeniser, which converts raw characters into particular token types such as
`NAME`, `STRING`, `NUMBER`, `COMMENT`, etc.

Because it must be possible to regenerate kat script including comments and whitespace from a parsed
Finesse model, the kat parser produces a `concrete` syntax tree rather than an abstract syntax tree
as is more typical. The tokeniser therefore does not ignore any token types, and the parser produces
productions containing whitespace and comment tokens.

In the documentation below, tokens of a particular type are referred to using uppercase, such as
``NUMBER`` to distinguish them from parsed productions such as ``expr`` (expression).

Tokeniser
*********

The available kat script token types are defined in ``src/finesse/script/tokens.py`` using regular
expressions. Text may match multiple token types, but the order in which they are defined in the
overall regular expression that is built from the individual token expressions (in
````src/finesse/script/tokens.py``) determines the matching priority.

``NUMBER``
~~~~~~~~~~

Numbers may be integer, float, imaginary, scientific, and may contain SI prefices such as `k`.
Scientific forms cannot also use SI prefices. Number tokens are _not_ tokenised with signs. Such
`unary` operators are parsed together with tokens into functions in the parsing stage. Similarly,
complex numbers are actually represented by two tokens (the real and imaginary parts) and a binary
operator (``+`` or ``-``), built by the parser into functions.

Parser
******

The parser reads the token stream until exhausted and attempts to reduce them to `productions`,
which are containers representing particular rules in kat script grammar. The kat script parser
implementation is a so-called `packrat` parser, using recursive descent to perform unlimited
lookahead, in contrast to e.g. `LALR(1)` parsers that can only look at the next character to decide
which production to use to reduce the current tokens. This algorithm uses potentially unlimited
memory but is guaranteed to run in linear time. In practice memory use is limited by the input
script size and kat script grammar, which are both typically small with respect to available memory
on modern computers.

The first parser rule searches for *all* tokens followed by an ``ENDMARKER``. The ``ENDMARKER`` is a
special token yielded by the tokeniser to indicate the end of the file, and there should only be
one, which indicates the parsing should stop. Within the tokens it sees, the parser then looks for
*lines* (groups of tokens ending with a ``NEWLINE``) containing ``statement`` productions, which can
themselves be either ``element`` or ``function`` productions that accept one or more arguments.
These productions accept the same types of arguments but differ in the way they require them to be
delimited: in the case of ``element`` arguments, the delimiters are spaces (on a single line),
whereas for function arguments the delimiters are ``COMMA`` (and whitespace and newlines are
optional).

Arguments can be numbers, expressions, references and strings. Expressions can be arbitrarily nested
and take more care to parse in a way that obeys operator precedence; multiple rules are therefore
required.

Error handling in the parser is not "free". Due to the nature of the recursive descent algorithm, if
the syntax is incorrect the parser will back-track to the last successful production and try the
next rule. If all available alternative rules are exhausted, only then would a syntax error normally
be raised. This leads to unhelpful error messages, without any indication as to the syntax that
actually caused the error, because the parser back-tracked all the way to the first rule. It is
therefore also important to build a number of special rules into the grammr that match common error
conditions, which can then trigger more useful error messages.

Compiler
********

.. todo:: document the compiler section.

- filling graph
- resolving references, topological ordering
- compiling
  - self-references
  - eager evaluation
