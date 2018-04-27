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

.. figure:: ../../resources/dir_structure.png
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
        documenting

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

Writing Sphinx Compatible Docstrings
------------------------------------

To produce well formatted API documentation for Finesse, all module, class and function docstrings
should be written in the Sphinx-style which enables correct parsing of the parameters and types. A
good example of this docstrings style is shown in the code snippet for the 
:func:`~finesse.components.Space.ABCD` method of ``finesse.components.Space`` below::

    def ABCD(self, from_node, to_node, direction='x'):
        r"""Computes and returns the ABCD matrix of this space component. This is
        given by,

        .. math::
            M_s = \begin{pmatrix}
                        1 & \frac{L}{n_r} \\
                        0 & 1
                    \end{pmatrix},

        where :math:`L` is the length of the space and :math:`n_r` is the index
        of refraction.

        :param from_node: Node to compute ABCD matrix from.
        :type from_node: str
        :param to_node: Node to compute ABCD matrix to.
        :type to_node: str
        :param direction: Direction of ABCD matrix computation.
        :type direction: str
        :returns: The ABCD matrix (``np.matrix``) for this space object.
        """
        return np.matrix([[1.0, self.L/self.nr], [0.0, 1.0]])

There are a few key points to note with regards to the docstring shown above:

- the docstring is specified as raw to avoid requiring double backslashes for LaTeX commands,
- inline maths is rendered via the directive `:math:`<target>``,
- display maths is rendered via the directive `.. math::<target>` where `<target>` is on a new line and indented,
- parameters of a method are documented in two steps:

    - first using `:param <param_name>: <definition>`,
    - [optional] then the type of the parameter is obtained through `:type <param_name>: <type>`,

- the return value (if any) is then documented with `:returns: <description>`.