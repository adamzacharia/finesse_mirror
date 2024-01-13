import pytest
import numpy as np
import finesse.thermal.hello_vinet as hv
from finesse.thermal.hello_vinet import (
    zeros_of_xjn_1_minus_chi_jn,
    thermal_lenses_HG00,
    substrate_temperatures_HG00,
    surface_deformation_coating_heating_HG00,
    surface_deformation_substrate_heating_HG00,
    get_p_n_s_numerical,
    eval_p_n_s_numerical,
    quasistatic_thermal_lens_coating_absorption_2009,
    quasistatic_thermal_lens_coating_absorption_1990,
    zeros_of_usinu_chi_cosu,
    usinu_chi_minus_cosu,
)
from scipy.special import jv, eval_hermite
from finesse.materials import FusedSilica
from os import path


@pytest.mark.parametrize("chi", (1e-4, 1, 100))
@pytest.mark.parametrize("n_max", (10,))
@pytest.mark.parametrize("s_max", (10, 50))
def test_zeros_of_xjn_1_minus_chi_jn(chi, n_max, s_max):
    ns = np.arange(n_max + 1)
    eta = zeros_of_xjn_1_minus_chi_jn(chi, n_max, s_max, 1e-6)
    x = eta
    zeros = x * jv(ns[:, np.newaxis] + 1, x) - chi * jv(ns[:, np.newaxis], x)
    assert abs(zeros).max() < 1e-5


@pytest.mark.parametrize("a", (1e-4, 1, 100))
@pytest.mark.parametrize("h", (1e-4, 1, 100))
@pytest.mark.parametrize("s_max", (10, 50))
@pytest.mark.parametrize("T_ext", (1, 300, 1000))
def test_zeros_of_usinu_chi_cosu(a, h, s_max, T_ext):
    material = FusedSilica
    zeros = zeros_of_usinu_chi_cosu(a, h, s_max, T_ext, material)
    chi = 4 * material.emiss * 5.6710e-8 * T_ext**3 * a / material.kappa
    chi_ = chi * h / (2 * a)
    y = usinu_chi_minus_cosu(zeros, chi_)
    assert np.allclose(y, 0)


def test_zeros_of_usinu_chi_cosu_fixed():
    # Checked zeros, make sure none get missed
    ZEROS = np.array(
        [
            1.37155677e-02,
            3.14165254e00,
            6.28321525e00,
            9.42479792e00,
            1.25663856e01,
            1.57079752e01,
            1.88495659e01,
            2.19911571e01,
            2.51327487e01,
            2.82743405e01,
            3.14159325e01,
            3.45575246e01,
            3.76991168e01,
            4.08407091e01,
            4.39823014e01,
            4.71238938e01,
            5.02654862e01,
            5.34070786e01,
            5.65486711e01,
            5.96902636e01,
        ]
    )

    a = 100
    h = 0.0001
    s_max = 20
    T_ext = 293

    zeros = zeros_of_usinu_chi_cosu(a, h, s_max, T_ext, FusedSilica)

    assert np.allclose(zeros, ZEROS)


@pytest.mark.parametrize("a", (0.1, 1))
@pytest.mark.parametrize("h", (0.1, 1))
@pytest.mark.parametrize("w", (0.01, 0.05))
@pytest.mark.parametrize("s_max", (10,))
def test_integrate_sub_T_vs_direct(a, h, w, s_max):
    r = np.linspace(0, a, 100)
    z = np.linspace(-h / 2, h / 2, 1000)
    dz = z[1] - z[0]
    material = FusedSilica

    Z_coat_per_W, Z_bulk_per_W = thermal_lenses_HG00(r, a, h, w, material, s_max=s_max)

    T_coat_per_W, T_bulk_per_W = substrate_temperatures_HG00(
        r, z, a, h, w, material, s_max=s_max
    )

    int_coat = dz * material.dndT * (T_coat_per_W).sum(0)
    int_bulk = dz * material.dndT * (T_bulk_per_W).sum(0)

    # loose requirements that the numerical integral is about the same as the direct calculation
    assert (abs(int_coat - Z_coat_per_W) / abs(Z_coat_per_W)).max() < 0.03
    assert (abs(int_bulk - Z_bulk_per_W) / abs(Z_bulk_per_W)).max() < 0.03


def test_coating_heating_thermo_refractive_and_elastic_vs_fea(request):
    """Tests HV gives similar result to FEA."""
    FEA = np.load(
        path.join(
            path.dirname(request.fspath),
            "test_hello_vinet_fea_data_coating_heating.npz",
        )
    )
    R_ap = 0.17
    h = 0.2
    w = 53e-3
    material = FusedSilica
    r = FEA["surface"][:, 0]

    W_z_coat_per_W = thermal_lenses_HG00(
        r, R_ap, h, w, material, s_max=7, root_accuracy=1e-3
    )[0]
    W_z_coat_per_W -= abs(W_z_coat_per_W).max()

    assert abs(W_z_coat_per_W - FEA["substrate"][:, 1]).max() < 15e-9

    Z = -surface_deformation_coating_heating_HG00(
        FEA["surface"][:, 0], R_ap, h, w, material, s_max=7, root_accuracy=1e-3
    )
    Z -= abs(Z).min()

    assert abs(Z - FEA["surface"][:, 1]).max() < 2e-9


def test_substrate_heating_thermo_refractive_and_elastic_vs_fea(request):
    FEA = np.load(
        path.join(
            path.dirname(request.fspath),
            "test_hello_vinet_fea_data_bulk_heating.npz",
        )
    )
    R_ap = 0.17
    h = 0.2
    w = 53e-3
    material = FusedSilica
    r = FEA["r"]

    W_z_bulk_per_W = thermal_lenses_HG00(
        r, R_ap, h, w, material, s_max=7, root_accuracy=1e-3
    )[1]

    assert abs(W_z_bulk_per_W - FEA["substrate"]).max() < 15e-9

    Z = surface_deformation_substrate_heating_HG00(
        r, R_ap, h, w, material, s_max=7, root_accuracy=1e-3
    )

    assert abs(Z - FEA["surface"]).max() < 2e-9


def test_numerical_p_n_s_fit():
    """Tests fourier-bessel decomposition fit."""
    a = 0.17
    w = 53e-3
    r = np.linspace(0, a, 101)
    # 5th order hermite radial distribution
    E = eval_hermite(5, np.sqrt(2) * r / w) * np.exp(-((r / w) ** 2))
    I = E * E
    fit = get_p_n_s_numerical(I, a, 20, FusedSilica)
    assert abs(I - eval_p_n_s_numerical(fit)).max() < 1


def test_substrate_deformation_vs_surface():
    def subtract_min(arr):
        return arr - arr.min()

    w = 53e-3  # beam radius in metres
    a = 170e-3  # radius of optic
    h = 0.2  # thickness of itm

    r = np.linspace(-a, a, 100)  # radial points along optic
    z = np.linspace(-h / 2, +h / 2, 1000)  # depth points along optic
    # @@@ using the full 2d substrate_thermal_expansion_depth_HG00 function @@@
    # 2d array of displacements of the optic due to CP AR1 coating heating
    Uz_method2 = hv.surface_deformation_coating_heating_HG00(
        r, a, h, w, FusedSilica
    ) * (FusedSilica.nr - 1)
    Uz_2d_method1 = hv.substrate_thermal_expansion_depth_HG00(
        r, z, a, h, w, FusedSilica, s_max=20
    ) * (FusedSilica.nr - 1)

    assert np.allclose(subtract_min(Uz_method2), subtract_min(Uz_2d_method1[0, :]))


@pytest.mark.parametrize(
    "quasistatic_thermal_lens_coating_absorption",
    (
        quasistatic_thermal_lens_coating_absorption_2009,
        quasistatic_thermal_lens_coating_absorption_1990,
    ),
)
def test_time_vs_steady_state(quasistatic_thermal_lens_coating_absorption):
    T_ext = 293.15
    h = 0.2
    a = 0.17
    w = 53e-3
    r = np.linspace(0, a, 101)
    t = np.array([np.inf])  # some long time to get to steady state
    s_max = 20
    j_max = 5
    root_accuracy = 1e-3
    material = FusedSilica

    opd_t_r = quasistatic_thermal_lens_coating_absorption(
        t, r, a, h, w, material, T_ext, s_max, j_max, root_accuracy
    ).squeeze()
    opd_t_r -= opd_t_r[0]

    Z_coat, _ = thermal_lenses_HG00(
        r,
        a,
        h,
        w,
        material,
        T_ext=T_ext,
        n_max=0,
        s_max=s_max,
        root_accuracy=root_accuracy,
    )
    Z_coat -= Z_coat[0]
    assert np.allclose(Z_coat, opd_t_r)
