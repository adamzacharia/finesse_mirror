# Reference tests

## Introduction

Reference tests verify the consistency of output produced by specific models throughout the development of Finesse by comparing the output to value within a static reference-data file. These tests are intended to be lightweight by testing only a few curated values, allowing them to being integrated into the developer workflow without burdening the test suite.

A reference test consists of three parts:

1) a katfile (with extension `.kat`) which contains a model that outputs a selection of values
2) a static reference-data file (with extension `.ref`) which contains expected output values
3) a test function which is automatically generated based upon the presence of the katfile and reference file.

## Creating a reference test

1) Create a katfile which contains the model and produces a curated output (using `sweep` or `xaxis`)
2) Create the reference data file by saving the output of the model. This is most easily done with `numpy.savetxt()`

TODO: This could be stored as a utility function, something like `create_ref_data('path/to/file.kat')`

```python
import numpy
from tests.reference.test_reference_tests import run_kat

ref_path = 'path/to/file.ref'
kat_path = 'path/to/file.kat'

numpy.savetxt(ref_path, run_kat(kat_path))
```
3) Place both files into the `tests/reference/scripts` directory (and appropriate subdirectory).

### The `.kat` file

The katfile must meet the following requirements:

1) filename must have `.kat` extension,
2) it must contain valid katscript,
3) and it must produce a single set of output values (via `sweep` or `xaxis`).

### The `.ref` file

The reference file must meet the following requirements:

1) filename must have `.ref` extension,
2) file must exist in same directory as its katfile,
2) must be formatted correctly (using `numpy.savetxt`)

## Running the reference tests
All reference tests can be executed with `pytest tests/reference` or with the full test suite.

Reference tests are automatically generated using [pytest's parametrization](https://docs.pytest.org/en/6.2.x/example/parametrize.html?highlight=parametrization) by checking for the existence of paired `.kat` and `.ref` files within the `tests/reference/scripts` directory.

### Identifying reference tests
Each pair generates one test and is identified by its `_`-delimited local path and filename prefixed with `ref_`. Individual reference tests can be executed with the `-k` option and passing the test id (e.g., `pytest tests/reference -k ref_example`).

For example, a kat/ref pair with filename `example_test.[kat|ref]` located in the `tests/reference/scripts/examples/` directory will be identified as `ref_examples_example_test`.
