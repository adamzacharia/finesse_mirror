"""Plane wave mirror tests"""

# FIXME (ssl): it would be nice to use fixtures with @pytest.mark.parametrize but this isn't allowed
# in pytest as of writing.

import pytest
import numpy as np
from numpy.testing import assert_allclose


@pytest.fixture
def forward_model(model):
    model.parse(
        """
        laser l1 P=1  # Laser with 1W power at the default frequency.
        space s1 l1.p1 m1.p1 L=1 # Space of 1m length.
        mirror m1 R=0.5 T=0.5 phi=0  # Mirror with R=T=0.5 at zero tuning.
        ad ad_trans m1.p2.o 0  # `amplitude' detector for light transmitted through the mirror
        ad ad_refl m1.p1.o 0  # `amplitude' detector for light reflected from the mirror
        """
    )

    return model


@pytest.fixture
def reverse_model(model):
    model.parse(
        """
        laser l1 P=1  # Laser with 1W power at the default frequency.
        space s1 l1.p1 m1.p2 L=1 # Space of 1m length.
        mirror m1 R=0.5 T=0.5 phi=0  # Mirror with R=T=0.5 at zero tuning.
        ad ad_trans m1.p1.o 0  # `amplitude' detector for light transmitted through the mirror
        ad ad_refl m1.p2.o 0  # `amplitude' detector for light reflected from the mirror
        """
    )

    return model


def test_mirror_transmissivity_forward(forward_model):
    """Test sweeping a mirror's transmissivity from forward direction"""
    forward_model.parse(
        """
        xaxis m1.T lin 0.5 0 100  # Sweep mirror transmissivity from 0.5 to 0 with 100 steps
        """
    )

    out = forward_model.run()
    xaxis = np.linspace(0.5, 0, 101)
    transmitted = 1j * xaxis ** 0.5
    reflected = np.ones(101) * 0.5 ** 0.5

    assert_allclose(out["ad_trans"], transmitted, rtol=1e-5, atol=1e-8)
    assert_allclose(out["ad_refl"], reflected, rtol=1e-5, atol=1e-8)


def test_mirror_transmissivity_reverse(reverse_model):
    """Test sweeping a mirror's transmissivity from reverse direction"""
    reverse_model.parse(
        """
        xaxis m1.T lin 0.5 0 100  # Sweep mirror transmissivity from 0.5 to 0 with 100 steps
        """
    )

    out = reverse_model.run()
    xaxis = np.linspace(0.5, 0, 101)
    transmitted = 1j * xaxis ** 0.5
    reflected = np.ones(101) * 0.5 ** 0.5

    assert_allclose(out["ad_trans"], transmitted, rtol=1e-5, atol=1e-8)
    assert_allclose(out["ad_refl"], reflected, rtol=1e-5, atol=1e-8)


def test_mirror_reflectivity_forward(forward_model):
    """Test sweeping a mirror's reflectivity from forward direction"""
    forward_model.parse(
        """
        xaxis m1.R lin 0.5 0 100  # Sweep mirror reflectivity from 0.5 to 0 with 100 steps
        """
    )

    out = forward_model.run()
    xaxis = np.linspace(0.5, 0, 101)
    reflected = xaxis ** 0.5
    transmitted = 1j * np.ones(101) * 0.5 ** 0.5

    assert_allclose(out["ad_trans"], transmitted, rtol=1e-5, atol=1e-8)
    assert_allclose(out["ad_refl"], reflected, rtol=1e-5, atol=1e-8)


def test_mirror_reflectivity_reverse(reverse_model):
    """Test sweeping a mirror's reflectivity from reverse direction"""
    reverse_model.parse(
        """
        xaxis m1.R lin 0.5 0 100  # Sweep mirror reflectivity from 0.5 to 0 with 100 steps
        """
    )

    out = reverse_model.run()
    xaxis = np.linspace(0.5, 0, 101)
    reflected = xaxis ** 0.5
    transmitted = 1j * np.ones(101) * 0.5 ** 0.5

    assert_allclose(out["ad_trans"], transmitted, rtol=1e-5, atol=1e-8)
    assert_allclose(out["ad_refl"], reflected, rtol=1e-5, atol=1e-8)


@pytest.mark.xfail()
def test_mirror_loss_forward(forward_model):
    """Test sweeping a mirror's loss from forward direction"""
    # FIXME: This test will fail until
    forward_model.parse(
        """
        xaxis m1.L lin 0 1 100  # Sweep mirror loss from 0 to 1 with 100 steps
        """
    )

    out = forward_model.run()
    xaxis = np.linspace(0, 1, 101)
    reflected = (0.5 * (1 - xaxis)) ** 0.5
    transmitted = 1j * reflected

    assert_allclose(out["ad_trans"], transmitted, rtol=1e-5, atol=1e-8)
    assert_allclose(out["ad_refl"], reflected, rtol=1e-5, atol=1e-8)


@pytest.mark.xfail()
def test_mirror_loss_reverse(reverse_model):
    """Test sweeping a mirror's loss from reverse direction"""
    # FIXME: This test will fail until
    reverse_model.parse(
        """
        xaxis m1.L lin 0 1 100  # Sweep mirror loss from 0 to 1 with 100 steps
        """
    )

    out = reverse_model.run()
    xaxis = np.linspace(0, 1, 101)
    reflected = (0.5 * (1 - xaxis)) ** 0.5
    transmitted = 1j * reflected

    assert_allclose(out["ad_trans"], transmitted, rtol=1e-5, atol=1e-8)
    assert_allclose(out["ad_refl"], reflected, rtol=1e-5, atol=1e-8)


def test_mirror_tuning_forward(forward_model):
    """Test sweeping a mirror's tuning from forward direction"""
    forward_model.parse(
        """
        xaxis m1.phi lin 0 180 100  # Sweep mirror tuning
        """
    )

    out = forward_model.run()
    reflected = 0.5 ** 0.5 * np.exp(2j * np.radians(np.linspace(0, 180, 101)))
    transmitted = 1j * np.ones(101) * 0.5 ** 0.5

    assert_allclose(out["ad_trans"], transmitted, rtol=1e-5, atol=1e-8)
    assert_allclose(out["ad_refl"], reflected, rtol=1e-5, atol=1e-8)


def test_mirror_tuning_reverse(reverse_model):
    """Test sweeping a mirror's tuning from reverse direction"""
    reverse_model.parse(
        """
        xaxis m1.phi lin 0 180 100  # Sweep mirror tuning
        """
    )

    out = reverse_model.run()
    reflected = 0.5 ** 0.5 * np.exp(2j * np.radians(np.linspace(0, 180, 101)))
    transmitted = 1j * np.ones(101) * 0.5 ** 0.5

    assert_allclose(out["ad_trans"], transmitted, rtol=1e-5, atol=1e-8)
    assert_allclose(out["ad_refl"], reflected.conj(), rtol=1e-5, atol=1e-8)


@pytest.fixture
def signal_refl_mech_z_model():
    import finesse

    IFO = finesse.Model()
    IFO.parse(
        f"""
    l l1 P=1
    s s1 l1.p1 m1.p1 L=0
    m m1 R=0.9 T=0.1 phi=100

    ad carrier m1.p1.o 0
    ad upper m1.p1.o &fsig.f
    ad lower m1.p1.o -&fsig.f
    fsig 100

    sgen sig m1.mech.z
    """
    )

    return IFO


def test_signal_refl_mech_z_model_sympy(signal_refl_mech_z_model):
    import sympy as sy

    IFO = signal_refl_mech_z_model
    out = IFO.run()
    r, m, k, t, z, Omega, Omega0, phi = sy.var("r m k t z Omega Omega_0 phi", real=True)
    E0 = sy.var("E_0", real=False)
    # extra minus sign here because we are
    # exp(-ikz) usual space propagator and
    # mirror normal motion for z is in the negative direction from port 1 side
    # so overall no minus sign here
    # phi propgation up to mirror suface, then AC term 2kz reflection
    Er = r * E0 * sy.exp(2j * k * z + 1j * phi)
    Er2 = Er.subs(z, z + m * sy.cos(Omega * t))
    Er3 = Er2.series(m, n=2).rewrite(sy.exp).removeO().expand()
    # Extract upper and lower signal side band terms
    a = sy.Wild("a")
    b = sy.Wild("b")
    expr = Er3
    fields = {0: 0, 1: 0, -1: 0}

    for _ in expr.expand().args:
        match = _.match(a * sy.exp(b * 1j * Omega * t))

        if match is None:
            fields[0] += _ * sy.exp(1j * phi)  # phi propagation away from mirror
        else:
            fields[int(match[b])] += match[a] * sy.exp(
                1j * phi * (1 + match[b] * Omega / Omega0)
            )  # plus phi propagation away from mirror

    f0 = 299792458 / IFO.lambda0
    values = {
        r: sy.sqrt(IFO.m1.R),
        E0: sy.sqrt(IFO.l1.P),
        k: 2 * sy.pi / IFO.lambda0,
        m: 1,  # signal amplitude
        phi: np.deg2rad(IFO.m1.phi.value),  # signal phase
        z: 0,
        Omega0: 2 * sy.pi * f0,
        Omega: 2 * sy.pi * (IFO.fsig.f),
    }
    carrier = complex(fields[0].subs(values))
    upper = complex(fields[1].subs(values))
    lower = complex(fields[-1].subs(values))

    assert abs(carrier - out["carrier"]) / abs(carrier) < 1e-15
    assert abs(upper - out["upper"]) / abs(upper) < 1e-15
    assert abs(lower - out["lower"]) / abs(lower) < 1e-15


@pytest.fixture
def radiation_pressure_single_side_model(model):
    model.parse(
        """
        l l1 P=3
        s s1 l1.p1 m1.p1 L=5
        m m1 R=0.5 T=0.4
        free_mass m1_sus m1.mech 0.5e-3

        ad upper s1.p1.o &fsig.f
        ad lower s1.p1.o -&fsig.f

        fsig 0.1
        sgen sig l1.amp.i 0.1

        xaxis sig.f log 0.1 1e7 400
    """
    )

    return model


@pytest.fixture
def radiation_pressure_two_sides_one_modulation_model(model):
    model.parse(
        """
        l l1 P=3
        s s1 l1.p1 m1.p1 L=5
        m m1 R=1 T=0
        s s2 m1.p2 l2.p1 L=5
        l l2 P=2

        free_mass m1_sus m1.mech 0.5e-3

        ad upper s2.p2.o &fsig.f
        ad lower s2.p2.o -&fsig.f

        fsig 0.1
        sgen sig l1.amp.i 0.1

        xaxis sig.f log 0.1 1e7 400
    """
    )

    return model


@pytest.fixture
def radiation_pressure_two_sides_two_modulations_model(model):
    model.parse(
        """
        l l1 P=3
        s s1 l1.p1 m1.p1 L=5
        m m1 R=1 T=0
        s s2 m1.p2 l2.p1 L=5
        l l2 P=4

        free_mass m1_sus m1.mech 0.5e-3

        ad upper_left s1.p1.o &fsig.f
        ad lower_left s1.p1.o -&fsig.f

        ad upper_right s2.p2.o &fsig.f
        ad lower_right s2.p2.o -&fsig.f

        fsig 0.1
        sgen sig1 l1.amp.i 0.1
        sgen sig2 l2.amp.i 0.1 phase=29

        xaxis fsig.f log 0.1 1e7 400
    """
    )

    return model


def test_radiation_pressure_single_side(radiation_pressure_single_side_model):
    """
    Test modulation of signal sidebands by radiation pressure forces on a mirror's front side.
    """
    import sympy as sy
    import scipy.constants as constants

    model = radiation_pressure_single_side_model
    out = model.run()

    c, L, P, m, n, R, T, omega, lambda0 = sy.var(
        "c L P m n R T omega lambda0", real=True
    )
    tau = L / c
    omega_0 = 2 * sy.pi * c / lambda0
    r = sy.sqrt(R)

    # Effective modulation index due to radiation pressure feedback
    rp_mod_index = 2 * n * (1 + R - T) * P * omega_0 / (m * c ** 2 * omega ** 2)

    upper = r * sy.sqrt(P) * sy.exp(-2j * omega * tau) * (n + 2j * rp_mod_index) / 4
    lower = r * sy.sqrt(P) * sy.exp(2j * omega * tau) * (n + 2j * rp_mod_index) / 4

    values = {
        c: constants.c,
        L: model.elements["s1"].L,
        P: model.l1.P,
        m: model.m1_sus.mass,
        R: model.m1.R,
        T: model.m1.T,
        n: model.sig.amplitude,
        lambda0: model.lambda0,
    }

    upper = sy.lambdify(omega, upper.subs(values))(2 * np.pi * out.x[0])
    lower = sy.lambdify(omega, lower.subs(values))(2 * np.pi * out.x[0])

    assert np.all(abs(upper - out["upper"]) / abs(upper) < 1e-13)
    assert np.all(abs(lower - out["lower"]) / abs(lower) < 1e-13)


def test_radiation_pressure_two_sides_one_mod(
    radiation_pressure_two_sides_one_modulation_model,
):
    """
    Test creation of signal sidebands on a mirror's back side, by
    radiation pressure forces on a mirror's front side.
    """
    import sympy as sy
    import scipy.constants as constants

    model = radiation_pressure_two_sides_one_modulation_model
    out = model.run()

    c, L2, P1, P2, m, n, R, omega, lambda0 = sy.var(
        "c L2 P1 P2 m n R omega lambda0", real=True
    )
    tau = L2 / c
    omega_0 = 2 * sy.pi * c / lambda0
    r = sy.sqrt(R)

    # Effective modulation index due to radiation pressure feedback
    rp_mod_index = 2 * n * (1 + R) * P1 * omega_0 / (m * c ** 2 * omega ** 2)

    upper = r * sy.sqrt(P2) * sy.exp(-2j * omega * tau) * (-1j * rp_mod_index) / 2
    lower = r * sy.sqrt(P2) * sy.exp(2j * omega * tau) * (-1j * rp_mod_index) / 2

    values = {
        c: constants.c,
        L2: model.elements["s2"].L,
        P1: model.l1.P,
        P2: model.l2.P,
        m: model.m1_sus.mass,
        R: model.m1.R,
        n: model.sig.amplitude,
        lambda0: model.lambda0,
    }

    upper = sy.lambdify(omega, upper.subs(values))(2 * np.pi * out.x[0])
    lower = sy.lambdify(omega, lower.subs(values))(2 * np.pi * out.x[0])

    assert np.all(abs(upper - out["upper"]) / abs(upper) < 1e-13)
    assert np.all(abs(lower - out["lower"]) / abs(lower) < 1e-13)


def test_radiation_pressure_two_sides_two_mod(
    radiation_pressure_two_sides_two_modulations_model,
):
    """
    Test modulation of signal sidebands by radiation pressure forces on both sides of a mirror.
    """
    import sympy as sy
    import scipy.constants as constants

    # N.B. This test assumes model.s1.L == model.s2.L
    model = radiation_pressure_two_sides_two_modulations_model
    out = model.run()

    c, L, P1, P2, m, n1, n2, psi, R, omega, lambda0 = sy.var(
        "c L P1 P2 m n1 n2 psi R omega lambda0", real=True
    )
    tau = L / c
    omega_0 = 2 * sy.pi * c / lambda0
    r = sy.sqrt(R)

    D = sy.sqrt(
        n1 ** 2 * P1 ** 2 - 2 * n1 * n2 * P1 * P2 * sy.cos(psi) + n2 ** 2 * P2 ** 2
    )
    theta_left = sy.atan2(n2 * P2 * sy.sin(psi), n1 * P1 - n2 * P2 * sy.cos(psi))
    theta_right = sy.atan2(n1 * P1 * sy.sin(-psi), n2 * P2 - n1 * P1 * sy.cos(-psi))
    # Effective modulation index due to radiation pressure feedback
    rp_mod_index = 1j * (1 + R) * D * omega_0 / (m * c ** 2 * omega ** 2)

    upper_left = (
        r
        * sy.sqrt(P1)
        * (
            (n1 / 4) * sy.exp(-1j * (2 * omega * tau))
            + rp_mod_index * sy.exp(-1j * (2 * omega * tau + theta_left))
        )
    )
    lower_left = (
        r
        * sy.sqrt(P1)
        * (
            (n1 / 4) * sy.exp(1j * (2 * omega * tau))
            + rp_mod_index * sy.exp(1j * (2 * omega * tau + theta_left))
        )
    )

    upper_right = (
        r
        * sy.sqrt(P2)
        * (
            (n1 / 4) * sy.exp(-1j * (2 * omega * tau))
            + rp_mod_index * sy.exp(-1j * (2 * omega * tau + theta_right))
        )
        * sy.exp(1j * psi)
    )
    lower_right = (
        r
        * sy.sqrt(P2)
        * (
            (n1 / 4) * sy.exp(1j * (2 * omega * tau))
            + rp_mod_index * sy.exp(1j * (2 * omega * tau + theta_right))
        )
        * sy.exp(-1j * psi)
    )

    values = {
        c: constants.c,
        L: model.elements["s1"].L,
        P1: model.l1.P,
        P2: model.l2.P,
        m: model.m1_sus.mass,
        R: model.m1.R,
        n1: model.sig1.amplitude,
        n2: model.sig2.amplitude,
        psi: np.radians(model.sig2.phase.value),
        lambda0: model.lambda0,
    }

    upper_left = sy.lambdify(omega, upper_left.subs(values))(2 * np.pi * out.x[0])
    lower_left = sy.lambdify(omega, lower_left.subs(values))(2 * np.pi * out.x[0])
    upper_right = sy.lambdify(omega, upper_right.subs(values))(2 * np.pi * out.x[0])
    lower_right = sy.lambdify(omega, lower_right.subs(values))(2 * np.pi * out.x[0])

    assert np.all(abs(upper_left - out["upper_left"]) / abs(upper_left) < 1e-13)
    assert np.all(abs(lower_left - out["lower_left"]) / abs(lower_left) < 1e-13)
    assert np.all(abs(upper_right - out["upper_right"]) / abs(upper_right) < 1e-13)
    assert np.all(abs(lower_right - out["lower_right"]) / abs(lower_right) < 1e-13)
