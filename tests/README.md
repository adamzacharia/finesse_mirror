# Testing Finesse
This project is configured with automated tests based on Python's `unittest` package. These tests
can be run manually by developers but are also run as part of the project's [continuous integration
pipeline on git.ligo.org](https://git.ligo.org/finesse/finesse3/pipelines).

Manual tests can be run with `python -m tests` from the root directory. Run the command without
arguments to see a list of available options.

## Finesse test directory structure
Here is a brief overview of the relevant testing directory structure:

```
[project root]
├── .gitlab-ci.yml         GitLab continuous integration (CI) configuration.
└── tests                  This directory.
    ├── README.md          This file.
    ├── __main__.py        Command line interface for running tests.
    ├── integration        Integration test directory.
    |   └── test_{*}.py    Integration test scripts.
    ├── unit               Unit test directory.
    |   └── test_{*}.py    Unit test scripts.
    └── validation         Validation test directory.
        └── test_{*}.py    Validation test scripts.
        └── {*}.ipynb      Validation notebooks
```

## Unit, integration and validation tests
Each test directory is intended for different purposes. Here are the recommended usage scenarios for
each type, in order from least to most complex and least to most resembling real use of the Finesse
package:

 - Unit tests are to test the behaviour of single functions, methods, classes, etc. for given sets
   of inputs. These tests should only test one function/method/class at a time, if necessary using
   [mock objects](https://en.wikipedia.org/wiki/Mock_object) to mimick the behaviour of other
   functions/methods/classes.
 - Integration tests are to test the behaviour of entire subsystems of the code. These generally
   don't need mock objects because they test real objects used together.
 - Validation tests are to test the correctness of the high level outputs from Finesse, such as
   its predicted interferometer behaviour. It may be useful to use validation tests to e.g. compare
   scripts using Finesse to analytical models, or to compare the results of two separate Finesse
   scripts, or to other simulation tools.
 - Validation notebooks are for more complex validation tests. These check
   behaviour against analytical models. Every notebook in this directrory is
   executed on a per commit bases by BrumSoftTest. See `000_example_validation_notebook.ipynb`
   for an example.

For more advanced test cases, it may be necessary to build mock objects or helper functions/classes.
Since the top level testing directory is itself a package (due to its `__init__.py`), these can be
added there.
