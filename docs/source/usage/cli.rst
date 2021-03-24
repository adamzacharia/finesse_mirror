.. include:: /defs.hrst
.. _cli:

Command line interface
======================

One way of using |Finesse| is via its powerful command line interface (CLI). When you
installed |Finesse|, a command was added to your environment called ``kat3`` which
allows you to access the CLI.

Usage
-----

|Finesse|'s CLI contains a main :program:`kat3` command and a number of subcommands.

Running and manipulating scripts
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

.. click:: finesse.__main__:cli
   :prog: kat3
   :nested: none

Specified on its own, the :program:`kat3` command lists the available subcommands. You
may also supply it with a kat script :option:`INPUT_FILE` as an argument to parse and
run the contents. If you require more fine-grained control over the simulation to be
performed, use :program:`kat3 run` instead.

.. click:: finesse.__main__:run
   :prog: kat3 run
   :nested: none

.. hint::

   :option:`INPUT_FILE` may be a real file or another stream (e.g. from chaining console
   commands). The ``-`` character may also be specified to signify that the input comes
   from ``stdin``.

.. click:: finesse.__main__:convert
   :prog: kat3 convert
   :nested: none

.. hint::

   If :option:`INPUT_FILE` is a |Finesse| 2 script, you also have to specify the
   :option:`--legacy` flag.

Extracting model information
~~~~~~~~~~~~~~~~~~~~~~~~~~~~

.. click:: finesse.__main__:info
   :prog: kat3 info
   :nested: none

.. click:: finesse.__main__:graph
   :prog: kat3 graph
   :nested: none

Beam tracing tools
~~~~~~~~~~~~~~~~~~

.. click:: finesse.__main__:mismatches
   :prog: kat3 mismatches
   :nested: none

.. click:: finesse.__main__:path
   :prog: kat3 path
   :nested: none

.. click:: finesse.__main__:trace
   :prog: kat3 trace
   :nested: none

.. click:: finesse.__main__:trace_animation
   :prog: kat3 trace-animation
   :nested: none

Configuration
~~~~~~~~~~~~~

.. click:: finesse.__main__:config
   :prog: kat3 config
   :nested: none

.. click:: finesse.__main__:config_edit
   :prog: kat3 config-edit
   :nested: none

.. click:: finesse.__main__:config_reset
   :prog: kat3 config-reset
   :nested: none

Controlling verbosity
---------------------

Error and warning messages issued by |Finesse|'s built-in logging system are shown by
default when running a command via the CLI. Log messages with lower severity can be made
visible through use of the :option:`--verbose` (or abbreviated :option:`-v`) flag on any
command. Specifying it once will result in miscellaneous information messages becoming
visible, and specifying it a further time (i.e. :option:`-vv`) will make debug messages
become visible. In contrast, specifying :option:`--quiet` (or abbreviated :option:`-q`)
one or more times will make |Finesse| show only errors and critical errors,
respectively.

By default, exceptions raised by |Finesse| code will display only the *message*. To also
display the exception's corresponding *traceback*, specify the :option:`--debug` flag.

Filtering log channels
~~~~~~~~~~~~~~~~~~~~~~

.. seealso:: :ref:`logging/Filtering log channels`

You may wish to exclude particular log channels from being displayed by the command line
interface. For instance, enabling ``DEBUG`` logs results in a large amount of messaging
from the parser. Channels can be disabled by passing a ``--log-exclude`` flag with a
pattern. This flag can be specified multiple times to exclude multiple patterns. Simple
wildcards are supported: use ``*`` for zero or more characters, ``?`` to match zero or
one of the previous character, ``[seq]`` to match any character in `seq`, and ``[!seq]``
to match any character *not* in `seq`. For example, to exclude channels containing
`script`, specify ``--log-exclude *script*``.
