"""
Comparing error signal gradient vs signal TF - should be "identical"
"""
import pytest
import finesse
import numpy as np


@pytest.fixture
def model_plane_wave():
    kat = finesse.Model()
    kat.parse(
        """
        l L0 P=1
        s s1 L0.p1 EOM.p1
        mod EOM f=100M midx=0.1 order=1 mod_type=pm
        s s2 EOM.p2 ITM.p1
        m ITM R=0.9 T=0.1 Rc=-2
        s sCAV ITM.p2 ETM.p1 L=1
        m ETM R=1 T=0 phi=1 Rc=2

        sgen sig ETM.mech.z 1 0

        pd1 REFL_I ITM.p1.o &EOM.f 0
        pd2 REFL_I_fsig ITM.p1.o &EOM.f 0 &fsig.f

        fsig(1)
        xaxis(ETM.phi, lin, -10, 10, 10000)
        """
    )

    return kat


@pytest.fixture
def sol_plane_wave(model_plane_wave):
    return model_plane_wave.run()


@pytest.fixture
def sol_hom(model_plane_wave):
    model_plane_wave.parse(
        """
        cav c1 ITM.p2.o
        modes(maxtem=1)
        """
    )
    model_plane_wave.L0.tem(0, 0, 1, 0)
    model_plane_wave.L0.tem(0, 1, 0.1, 0)

    return model_plane_wave.run()


def test_plane_wave_equal(sol_plane_wave):
    """
    The accuracy of these matching depends on the number of points used.
    """
    sol = sol_plane_wave
    k = 2 * np.pi / 1064e-9
    z = np.deg2rad(sol.x1) / k
    dz = z[1] - z[0]
    grad_res = np.gradient(sol["REFL_I"], dz)
    sig_res = abs(sol["REFL_I_fsig"]) * np.sign(sol["REFL_I_fsig"]).real

    assert all(abs(grad_res - sig_res) / abs(sig_res) < 0.01)


def test_hom_equal(sol_hom):
    """
    The accuracy of these matching depends on the number of points used.
    """
    sol = sol_hom
    k = 2 * np.pi / 1064e-9
    z = np.deg2rad(sol.x1) / k
    dz = z[1] - z[0]
    grad_res = np.gradient(sol["REFL_I"], dz)
    sig_res = abs(sol["REFL_I_fsig"]) * np.sign(sol["REFL_I_fsig"]).real

    assert all(abs(grad_res - sig_res) < 30e3)
