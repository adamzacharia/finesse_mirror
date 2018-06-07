.. _documenting:

Contributing to the Documentation
=================================

Here we will describe the procedure through which to contribute to these Finesse
documentation pages and guidelines for conventions and styles to use. The documentation
is built with `Sphinx <http://sphinx-doc.org/>`_ and uses  `reStructured Text
<http://docutils.sourceforge.net/rst.html>`_ (reST) for formatting and markdown support.

Structure of the Project
------------------------

The directory structure of the project is shown in the figure below. Each directory within
``finesse/docs/source/`` contains the documentation files which these pages are built from.
The sub-directories of the documentation each contain an ``index.rst`` file which links the
relevant pages to that section of the documentation.

.. figure:: ../resources/dir_structure.png
    :align: center

In order to expand a section of the documentation with another page, you must link your new
reST file in the ``index.rst`` file of that section. Below is an example showing the index
file for the :ref:`An Introduction to Finesse <intro>` section of the documentation::

    .. _intro:

    An Introduction to Finesse
    ==========================

    This section contains information regarding the key concepts of Finesse and
    how to use them to produce accurate frequency-domain models of any interferometer
    configuration you are considering.

    .. toctree::
        :maxdepth: 1

        installation
        key_concepts
        simple_example
        changes

The starting line (`.. _intro:`) defines a cross-reference label for the file so that
other reST files within the documentation can link to the introduction index page using
`:ref:`<intro>``. Within the snippet above a ``toctree`` is defined which links the listed
reST files to the index page for the introduction. As described earlier, if you wanted to
link a new reST file for a different topic within the introduction then you would simply add
the name of this file to the toctree directive list.

Auto-documenting the Code
-------------------------

Sphinx allows you to keep the detailed documentation pages separate from the actual API
documentation through the use of auto-documenting directives. An example of this within these
pages is the ``finesse.model.rst`` file in ``docs/source/api/``::

    ``finesse.model`` --- Simulation handler for Finesse
    ========================================================

    .. automodule:: finesse.model
        :members:

In this file we have the directive `.. automodule:: finesse.model` which grabs the docstrings
contained within the ``finesse.model`` sub-module of the finesse package and parses them to
produce nicely formatted documentation from them. The `:members:` option specified tells Sphinx
to document the classes contained within this sub-module as well as their member functions.

Comments and Todo items
-----------------------
The `.. todo::` directive will add a highlighted todo item in the manual, these should be used
only as placeholders for larger sections, such as  `.. todo:: This section is missing` for a missing
section. For internal todo items such as 'fix this later' a simple comment can be used, for example:
`.. Todo: fix this later`.

.. Todo test


Writing Sphinx Compatible Docstrings
------------------------------------

To produce well formatted API documentation for Finesse, all module, class and function docstrings
will be written in the `numpydoc <https://numpydoc.readthedocs.io/en/latest/format.html>`_ style (follow
the link for the style guide). If you installed Python through Anaconda then you should already
have the ``numpydoc`` extension installed, otherwise run ``pip install numpydoc`` to retrieve it.

.. note::

    There is currently no directly supported method for documenting properties in numpydoc, instead
    you should use the Sphinx formatting syntax in the docstrings for a class property. This involves
    using docstrings only for the "getter" and passing the tags `:getter:` and `:setter:` to document
    both. An example is shown below for the tuning (:math:`\phi`) property of the class :class:`.Surface`::

        @property
        def phi(self):
            """The microscopic tuning of the surface.

            :getter: Returns the surface tuning.
            :setter: Sets the surface tuning.
            """
            return self._phi

        @phi.setter
        def phi(self, value):
            self._phi = value

    The above docstrings result in the :attr:`.Surface.phi` documentation page.

Building the Documentation
--------------------------

The documentation can be built using the Makefile provided within the ``docs`` directory. Run ``make``
with no arguments to print a list of available output formats. The most common output format is HTML,
which can be produced with the command ``make html``. Note that in order to compile the documentation
certain extra dependencies are required. These are automatically installed when the project is
installed in ``dev`` mode, e.g. using ``pip install -e .[dev]``.