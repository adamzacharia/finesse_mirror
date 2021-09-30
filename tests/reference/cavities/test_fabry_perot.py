import numpy as np


def test_dc_power(refdata):
    assert np.all(refdata == 1)
