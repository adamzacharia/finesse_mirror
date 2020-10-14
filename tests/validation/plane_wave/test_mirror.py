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
        analysis xaxis m1.T lin 0.5 0 100  # Sweep mirror transmissivity from 0.5 to 0 with 100 steps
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
        analysis xaxis m1.T lin 0.5 0 100  # Sweep mirror transmissivity from 0.5 to 0 with 100 steps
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
        analysis xaxis m1.R lin 0.5 0 100  # Sweep mirror reflectivity from 0.5 to 0 with 100 steps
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
        analysis xaxis m1.R lin 0.5 0 100  # Sweep mirror reflectivity from 0.5 to 0 with 100 steps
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
        analysis xaxis m1.L lin 0 1 100  # Sweep mirror loss from 0 to 1 with 100 steps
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
        analysis xaxis m1.L lin 0 1 100  # Sweep mirror loss from 0 to 1 with 100 steps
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
        analysis xaxis m1.phi lin 0 180 100  # Sweep mirror tuning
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
        analysis xaxis m1.phi lin 0 180 100  # Sweep mirror tuning
        """
    )

    out = reverse_model.run()
    reflected = 0.5 ** 0.5 * np.exp(2j * np.radians(np.linspace(0, 180, 101)))
    transmitted = 1j * np.ones(101) * 0.5 ** 0.5

    assert_allclose(out["ad_trans"], transmitted, rtol=1e-5, atol=1e-8)
    assert_allclose(out["ad_refl"], reflected.conj(), rtol=1e-5, atol=1e-8)
