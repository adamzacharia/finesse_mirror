import pytest
import finesse


@pytest.fixture
def kat():
    kat = finesse.Model()
    kat.parse(
        """
    l l1 P=1
    s s1 l1.p1 m1.p1
    m m1 R=1 T=0
    free_mass m1_sus m1.mech mass=1

    fsig 1

    sgen sig l1.amp.i 1 0

    ad z m1.mech.z &fsig.f
    ad F_z m1.mech.F_z &fsig.f
    """
    )
    return kat


def test_disp_force_relation(kat):
    sol = kat.run()
    # z(f) = H(f) * F(f)
    # H(f) = -1/(M*f**2))
    assert abs(kat.m1_sus.mass - 1) < 1e-15
    assert abs(kat.fsig.f.value - 1) < 1e-15
    assert abs(sol["z"] - (-sol["F_z"])) < 1e-15


def test_disp_force_relation_2(kat):
    kat.m1_sus.mass = 123
    kat.fsig.f = 63456
    sol = kat.run()
    # z(f) = H(f) * F(f)
    # H(f) = -1/(M*f**2))
    assert abs(kat.m1_sus.mass - 123) < 1e-15
    assert abs(kat.fsig.f.value - 63456) < 1e-15
    assert abs(sol["z"] - (-1 / (63456 ** 2 * 123)) * sol["F_z"]) < 1e-15
