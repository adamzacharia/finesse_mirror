.. _code_style:

Finesse code style
------------------

In general, try to follow Flake8, pylint and Black code styles.

Specific notes
**************

``__init__.py`` files
~~~~~~~~~~~~~~~~~~~~~

To avoid Flake8 flagging imports in ``__init__.py`` files, the imports intended to be available to
other modules importing the package via ``from package import *`` should be explicitly listed in
``__all__`` as *strings*.

Absolute and relative imports
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Relative imports like ``from .script import parse`` are preferred in Finesse 3 to absolute imports
like ``from finesse.script import parse`` in order to take advantage of a few minor benefits:

* The import is guaranteed to get the intended sibling module. With absolute imports it's possible a
  different version of Finesse installed on the PATH with higher priority can be imported and wreak
  havoc.
* They allow you to install multiple versions of Finesse in your environment if you so wish, and
  have them all "just work".
* You often don't need to rename imports if you move subpackages around, e.g. an ``__init__.py``
  with ``from .parser import KatParser`` will import from ``.parser`` regardless of whether
  ``__init__.py`` is in ``/finesse/script/`` or ``/finesse/other/``.
* You can quickly see if an import is part of the same package or another one, e.g. a system
  library, based on whether or not it starts with ``..``.
* Less text. Instead of ``from finesse.script.parser import KatParser`` it's e.g.
  ``from .parser import KatParser``.
