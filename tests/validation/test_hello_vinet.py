import pytest
import numpy as np
from finesse.cymath.hello_vinet import (
    zeros_of_xjn_1_chi_jn,
    thermal_lenses,
    substrate_temperatures,
)
from scipy.special import jv
from finesse.materials import FusedSilica


@pytest.mark.parametrize("chi", (1e-4, 1, 100))
@pytest.mark.parametrize("n_max", (10,))
@pytest.mark.parametrize("s_max", (10, 50))
def test_zeros(chi, n_max, s_max):
    ns = np.arange(n_max)
    eta = zeros_of_xjn_1_chi_jn(chi, ns.size, s_max, 1e-14)
    x = eta
    zeros = x * jv(ns[:, np.newaxis] + 1, x) - chi * jv(ns[:, np.newaxis], x)
    assert abs(zeros).max() < 1e-10


@pytest.mark.parametrize("a", (0.1, 1))
@pytest.mark.parametrize("h", (0.1, 1))
@pytest.mark.parametrize("w", (1e-3, 0.01, 0.05))
@pytest.mark.parametrize("s_max", (10, 50))
def test_integrate_sub_T_vs_direct(a, h, w, s_max):
    r = np.linspace(0, a, 50)
    z = np.linspace(-h / 2, h / 2, 300)
    dz = z[1] - z[0]
    material = FusedSilica

    Z_coat_per_W, Z_bulk_per_W = thermal_lenses(
        r, a, h, w, material, 50e-6 * 100, 0.4e-6, s_max=s_max
    )

    T_coat_per_W, T_bulk_per_W = substrate_temperatures(
        r, z, a, h, w, material, 50e-6 * 100, 0.4e-6, s_max=s_max
    )

    int_coat = dz * material.dndT * (T_coat_per_W).sum(0)
    int_bulk = dz * material.dndT * (T_bulk_per_W).sum(0)

    # loose requirements that the numerical integral is about the same as the direct calculation
    assert (abs(int_coat - Z_coat_per_W) / abs(Z_coat_per_W)).max() < 0.01
    assert (abs(int_bulk - Z_bulk_per_W) / abs(Z_bulk_per_W)).max() < 0.01
