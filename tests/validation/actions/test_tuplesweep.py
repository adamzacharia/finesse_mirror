from finesse import Model
from finesse.analysis.actions import TupleSweep
from finesse.components import Laser, Mirror
from finesse.detectors import PowerDetector

import pytest
import numpy as np


@pytest.fixture
def tuplesweep_model() -> Model:
    m = Model()
    m.link(Laser("l1", P=1), Mirror("m1", R=0, T=0))
    m.add(PowerDetector("trans", m.m1.p2.o))
    return m


def test_tuple_sweep(tuplesweep_model):
    sol = tuplesweep_model.run(
        TupleSweep(("l1.P", "m1.T"), (np.array([1, 2, 3]), np.array([0.25, 0.5, 0.75])))
    )
    assert "trans" in sol.detectors
    np.testing.assert_allclose(sol["trans"], np.array([0.25, 1, 2.25]))


def test_tuple_sweep_params_arrays_unequal(tuplesweep_model):
    with pytest.raises(ValueError):
        tuplesweep_model.run(
            TupleSweep(
                ("l1.P", "m1.T"), (np.array([0.25]), np.array([0.25, 0.5, 0.75]))
            )
        )


def test_tuple_sweep_arrays_unequal(tuplesweep_model):
    with pytest.raises(ValueError):
        tuplesweep_model.run(
            TupleSweep(("l1.P", "m1.T"), (np.array([0.25, 0.5, 0.75]),))
        )
