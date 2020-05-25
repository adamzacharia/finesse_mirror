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

Absolute imports like ``from finesse.script import parse`` are preferred in Finesse 3 to relative
imports like ``from .script import parse`` because Cython has an `incompatibility with the latter
<https://stackoverflow.com/questions/56560007/building-python-package-containing-multiple-cython-extensions>`__.
While this only applies to cythonised code, we choose to apply this import style to the pure Python
parts of the code base as well for the sake of consistency. If this Cython issue gets fixed we can
return to using relative imports to take advantage of a few `minor benefits
<https://git.ligo.org/finesse/finesse3/-/issues/98>`__.
