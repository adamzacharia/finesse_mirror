.. include:: ../../defs.hrst

.. _testing:

Running and writing tests
-------------------------

.. todo:: Finish documenting the procedure for running and writing tests.

|Finesse| contains a large suite of tests. These are run automatically when changes are
made to the code and pushed to the git repository, but can also be run manually with
`pytest`.

Pytest
******

`Pytest <https://docs.pytest.org/>`__ is a framework for writing tests and provides a
number of useful features over the standard library's ``unittest``. Pytest strongly
encourages the use of `"fixtures" <https://docs.pytest.org/en/latest/fixture.html>`__
with tests, which are functions which set up test resources to be provided to tests
themselves. Fixtures are often used in |Finesse| testing to set up models, which
individual test functions then check. For more information, refer to the `Pytest
documentation <https://docs.pytest.org/en/latest/contents.html>`__.

Pytest is installed as part of the development dependencies for |Finesse|.

Running the tests provided with Finesse
***************************************

Pytest provides a command-line interface (CLI) for executing tests. To run all of the
tests, run the following command from the project root directory:

.. code:: bash

    pytest

Pytest's CLI can run individual or combinations of tests by specifying specific
subdirectories, modules or even particular functions. For instance, `functional tests
<Functional tests_>`_ can be run with ``pytest tests/functional``. Individual test
functions inside a module can be run by adding two colons and the name of the function
after the path to the module, e.g. ``pytest
tests/some/package/some/module.py::test_thing``.

See ``pytest -h`` for more details.

Displaying output and logs during tests
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Output from ``print`` statements is normally ignored by pytest, however it can be forced
to collect and display this output by passing the ``-s`` flag. Logs are also switched
off by default, but passing the ``--log-level`` argument with the relevant log level
(e.g. ``--log-level=debug``) switches this on.

Types of test
*************

There are two broad categories of test in the test directory: functiona and validation.
These are described in the following sections.

Functional tests
~~~~~~~~~~~~~~~~

These tests check the behaviour of individual parts of the code, such as functions,
classes and modules. They do not check the physical predictions of |Finesse|, just that
the building blocks are doing what they are supposed to do.

Functional tests may check the behaviour of atomic pieces of of code like functions,
methods, classes, etc. (usually called *unit* tests) or check behaviour of multiple
units together (usually called *integration* tests). These types of test sometimes use
*mock* objects to mimick the behaviour of context-dependent parts of the system in which
the code runs, such as the network, user input, or databases.

Validation tests
~~~~~~~~~~~~~~~~

Validation tests are to test the correctness of the high level outputs from |Finesse|,
such as its predicted interferometer behaviour. It may be useful to use validation tests
to e.g. compare scripts using |Finesse| to analytical models, or to compare the results
of two separate |Finesse| scripts, or to other simulation tools.

The validation test directory also contains IPython notebooks. These define more complex
validation tests which check behaviour against analytical models. Every notebook in the
validation directory is executed on a per commit bases by BrumSoftTest. See
``000_example_validation_notebook.ipynb`` for an example.

Writing tests
*************

Before starting, it is useful to take a look at existing tests and the `Pytest
documentation <https://docs.pytest.org/en/latest/contents.html>`__ to understand how to
write good (and bad) tests. More guidance for particular types of test is given in the
following sections.

Writing functional tests
~~~~~~~~~~~~~~~~~~~~~~~~

In order to test the functionality of a single unit, it is sometimes necessary to use
`mock objects <https://en.wikipedia.org/wiki/Mock_object>`__ to mimick the behaviour of
other functions/methods/classes required for the operation of the function under test.
Pytest provides tools for managing mock objects.
