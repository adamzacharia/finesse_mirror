import pytest
import numpy as np
from finesse.cymath.hello_vinet import zeros_of_xjn_1_chi_jn
from scipy.special import jv


@pytest.mark.parametrize("chi", (1e-2, 1, 100))
@pytest.mark.parametrize("n_max", (2, 10))
@pytest.mark.parametrize("s_max", (2, 50))
def test_zeros(chi, n_max, s_max):
    ns = np.arange(n_max)
    eta = zeros_of_xjn_1_chi_jn(chi, ns.size, s_max, 1e-14)
    x = eta
    zeros = x * jv(ns[:, np.newaxis] + 1, x) - chi * jv(ns[:, np.newaxis], x)
    assert abs(zeros).max() < 1e-10
