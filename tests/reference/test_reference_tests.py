"""Main test to run all reference tests."""

import finesse
import pytest
import numpy as np

from os import path
import glob


def get_kats(kats_dir):
    """Return all kat files within provided directory."""
    # get tests/reference path from file path
    # TODO: (jwp) assumes tests are relative to file location. Is there a better way to obtain this value?
    file_path = path.dirname(path.realpath(__file__))
    base_path = path.join(file_path, kats_dir)
    kats = glob.glob(path.join(base_path, "**", "*.kat*"), recursive=True)

    def idize(kat_path, base_path):
        """Create ID by stringing together subdirectories.

        Returns e.g., ref_sub1_sub2_testname
        """

        # strip off base path and extension
        id_path = path.relpath(kat_path, base_path).split(".")[0]

        # split subdirectories
        id_arr = path.normpath(id_path).split(path.sep)

        # join into delimited string
        id_str = "ref_" + "_".join(id_arr)

        return id_str

    def xfailize(kat_path):
        """Check for `.xfail` extension and apply appropriate mark."""
        return [pytest.mark.xfail] if kat_path.split(".")[-1] == "xfail" else []

    # wrap paths in pytest.param, applying test ID and marks
    params = [
        pytest.param(kat, id=idize(kat, base_path), marks=xfailize(kat)) for kat in kats
    ]

    return params


def run_kat(kat_file):
    """Run a kat file and return the solution."""

    # parse the file
    try:
        model = finesse.Model()
        model.parse_file(kat_file)

        # TODO: (jwp) Check for `sweep` to ensure proper output?

        return model.run()
    # TODO: (jwp) Handle ParseException, RunException
    except Exception:
        print("Unable to run kat file.")


def get_ref(kat_file):
    """Return data from associated reference file."""
    try:
        # get matching data file
        kat_dir = path.dirname(kat_file)
        kat_name = str(path.basename(kat_file)).split(".")[0]
        output_filename = f"{kat_name}.ref"

        return np.genfromtxt(
            path.join(kat_dir, output_filename),
            dtype=np.float64,
            comments="%",
        )
    # TODO: (jwp) Handle specific exceptions
    except Exception:
        print("Unable to load reference file '%s'." % output_filename)


@pytest.mark.parametrize("kat_path", get_kats("scripts"))
def test_kat(kat_path):
    """Assert the model output and reference data are equal."""

    # get model output
    out = run_kat(kat_path)

    # get reference data
    ref = get_ref(kat_path)

    # make assertion
    # TODO: (jwp) with tolerance (abs_tol = 0, rel_tol = 1e-10?)
    assert np.array_equal(ref, out["test_output"])
