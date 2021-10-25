"""Main test to run all reference tests."""

import pytest
import numpy as np
import finesse
from finesse.exceptions import FinesseException

from pathlib import Path


def get_comparison_paths(scripts_dir):
    """Return tuple of kat,ref files within provided directory."""
    # get tests/reference path from file path

    # TODO: (jwp) assumes tests are relative to file location.
    # Is there a better way to obtain this value?

    # herd the kats
    base_path = Path(__file__).parent.joinpath(scripts_dir)
    kats = base_path.rglob("**/*.kat*")

    def idize(kat_path: Path, base_path: Path):
        """Return ID with subdirectories, e.g., ref_sub1_sub2_testname."""

        # strip off base path
        id_path = kat_path.relative_to(base_path)

        return "_".join(
            [
                "ref",
                *id_path.parts[:-1],  # subdirectories
                id_path.parts[-1].split(".")[0],  # name without extensions
            ]
        )

    def xfailize(kat_path: Path):
        """Check for `.xfail` extension and apply appropriate mark."""
        return [pytest.mark.xfail] if kat_path.suffix == ".xfail" else []

    def get_ref(kat_path: Path):
        """Return the reference file if it exists, otherwise throw an error."""

        # extract name
        name = kat_path.parts[-1].split(".")[0]

        # put it back with ref
        ref_path = kat_path.parent.joinpath(name + ".ref")

        # file doesn't exist, if not xfail, throw error.
        if not ref_path.exists() and kat_path.suffix != ".xfail":
            # TODO: calling pytest.xfail during parametrization immediately
            # inturrupts the run, should instead flag the test as xfailing.
            pytest.fail("Reference file does not exist.")

        return ref_path

    # wrap paths in pytest.param, applying test ID and marks
    params = [
        pytest.param(kat, get_ref(kat), id=idize(kat, base_path), marks=xfailize(kat))
        for kat in kats
    ]

    return params


def run_kat(kat_path: Path):
    """Run a kat file and return the solution."""

    try:
        # parse the file
        model = finesse.Model()
        model.parse_file(kat_path)

        # run and return the model
        return model.run()
    except FinesseException as e:
        pytest.fail(type(e).__name__)


@pytest.mark.parametrize("kat_path,ref_path", get_comparison_paths("scripts"))
def test_kat(kat_path, ref_path):
    """Assert the model output and reference data are equal."""

    # get model output
    out = run_kat(kat_path)

    # get reference data
    ref = np.genfromtxt(ref_path, dtype=np.float64, comments="%")

    # make assertion
    # TODO: (jwp) with tolerance (abs_tol = 0, rel_tol = 1e-10?)
    assert np.array_equal(ref, out["test_output"])
