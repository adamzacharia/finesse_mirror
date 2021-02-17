.. _testing:

Running and writing tests
-------------------------

.. todo:: Finish documenting the procedure for running and writing tests.

Finesse 3 contains a large suite of tests. These are run automatically when changes are made to the
code and pushed to the git repository, but can also be run manually with `pytest`.

Pytest
******

`Pytest <https://docs.pytest.org/>`__ is a framework for writing tests and provides a number of
useful features over the standard library's ``unittest``. Pytest strongly encourages the use of
`"fixtures" <https://docs.pytest.org/en/latest/fixture.html>`__ with tests, which are functions
which set up test resources to be provided to tests themselves. Fixtures are often used in Finesse 3
testing to set up models, which individual test functions then check. For more information, refer to
the `Pytest documentation <https://docs.pytest.org/en/latest/contents.html>`__.

Pytest is installed as part of the development dependencies for Finesse 3.

Running the tests provided with Finesse 3
*****************************************

Pytest provides a command-line interface (CLI) for executing tests. To run all of the tests, run the
following command from the project root directory:

.. code:: bash

    pytest

Pytest's CLI can run individual or combinations of tests by specifying specific subdirectories,
modules or even particular functions. For instance, `functional tests <Functional tests_>`_ can be
run with ``pytest tests/functional``. Individual test functions inside a module can be run by adding
two colons and the name of the function after the path to the module, e.g. ``pytest
tests/some/package/some/module.py::test_thing``.

See ``pytest -h`` for more details.

Displaying output and logs during tests
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Output from ``print`` statements is normally ignored by pytest, however it can be forced to collect
and display this output by passing the ``-s`` flag. Logs are also switched off by default, but
passing the ``--log-level`` argument with the relevant log level (e.g. ``--log-level=debug``)
switches this on.

Types of test
*************

There are two broad categories of test in the test directory: functiona and validation. These are
described in the following sections.

Functional tests
~~~~~~~~~~~~~~~~

These tests check the behaviour of individual parts of the code, such as functions, classes and
modules. They do not check the physical predictions of Finesse, just that the building blocks are
doing what they are supposed to do.

Functional tests may check the behaviour of atomic pieces of of code like functions, methods,
classes, etc. (usually called *unit* tests) or check behaviour of multiple units together (usually
called *integration* tests). These types of test sometimes use *mock* objects to mimick the
behaviour of context-dependent parts of the system in which the code runs, such as the network, user
input, or databases.

Validation tests
~~~~~~~~~~~~~~~~

Validation tests are to test the correctness of the high level outputs from Finesse, such as its
predicted interferometer behaviour. It may be useful to use validation tests to e.g. compare scripts
using Finesse to analytical models, or to compare the results of two separate Finesse scripts, or to
other simulation tools.

The validation test directory also contains IPython notebooks. These define more complex validation
tests which check behaviour against analytical models. Every notebook in the validation directory is
executed on a per commit bases by BrumSoftTest. See ``000_example_validation_notebook.ipynb`` for an
example.

Writing tests
*************

Before starting, it is useful to take a look at existing tests and the `Pytest documentation
<https://docs.pytest.org/en/latest/contents.html>`__ to understand how to write good (and bad)
tests. More guidance for particular types of test is given in the following sections.

Writing functional tests
~~~~~~~~~~~~~~~~~~~~~~~~

In order to test the functionality of a single unit, it is sometimes necessary to use `mock objects
<https://en.wikipedia.org/wiki/Mock_object>`__ to mimick the behaviour of other
functions/methods/classes required for the operation of the function under test. Pytest provides
tools for managing mock objects.

Which should I write tests for: concrete classes or parents?
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

There is a somewhat "philosophical" choice to make when it comes to functional testing of classes
that inherit behaviour from other classes. A regular example in Finesse 3 is components, which
ultimately descend from :class:`~finesse.element.ModelElement` which requires the ``name``
parameter. :class:`~finesse.components.beamsplitter.Beamsplitter` and
:class:`~finesse.components.mirror.Mirror` descend from :class:`~finesse.element.ModelElement` via
:class:`~finesse.components.general.Surface`. Do we test :class:`~finesse.element.ModelElement`'s
``name`` getter and setter directly (perhaps via a `mock object
<https://en.wikipedia.org/wiki/Mock_object>`__, if abstract) or test every component's getter and
setter individually? Do we test :class:`~finesse.components.general.Surface` for the parameters it
provides to :class:`~finesse.components.beamsplitter.Beamsplitter` and
:class:`~finesse.components.mirror.Mirror` (e.g. ``R``, ``T`` and ``L``)?

The preferred approach with Finesse 3 is to in most cases **test the concrete classes directly**.
This results in many duplicate tests however it ensures that any overridden behaviour in child
classes is properly tested. This also ensures that the classes used by end users are the ones being
directly tested. An antidote to code duplication in such tests is to use pytest `fixtures
<https://docs.pytest.org/en/latest/fixture.html>`__. Individual tests where this guidance is broken
should ideally explain why in the docstring.

An example of applying the same tests to children of a parent class is in
``/tests/functional/components/``. The test classes in ``test_beamsplitter.py`` and
``test_mirror.py`` there, ``TestBeamsplitter`` and ``TestMirror``, respectively, inherit from
``TestSurface`` which defines many tests specific to surfaces. All that ``TestBeamsplitter`` and
``TestMirror`` have to do to get the tests defined in ``TestSurface`` to run on
:class:`~finesse.components.beamsplitter.Beamsplitter` and
:class:`~finesse.components.mirror.Mirror` objects is to define ``component`` fixtures in the same
modules.
