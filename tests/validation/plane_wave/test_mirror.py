"""Plane wave mirror tests"""

import pytest
from unittest import TestCase
from numpy.testing import assert_allclose
import finesse
import numpy as np


class MirrorTestCase(TestCase):
    """Basic plane wave mirror tests"""

    def setUp(self):
        self.kat = finesse.Model()
        self.kat.parse(
            """
        laser l1 P=1  # Laser with 1W power at the default frequency.
        space s1 l1.p1 m1.p1 L=1 # Space of 1m length.
        mirror m1 R=0.5 T=0.5 phi=0  # Mirror with R=T=0.5 at zero tuning.
        ad ad_trans m1.p2.o 0  # `amplitude' detector for light transmitted through the mirror
        ad ad_refl m1.p1.o 0  # `amplitude' detector for light reflected from the mirror
        """
        )

        self.reverse_kat = finesse.Model()
        self.reverse_kat.parse(
            """
        laser l1 P=1  # Laser with 1W power at the default frequency.
        space s1 l1.p1 m1.p2 L=1 # Space of 1m length.
        mirror m1 R=0.5 T=0.5 phi=0  # Mirror with R=T=0.5 at zero tuning.
        ad ad_trans m1.p1.o 0  # `amplitude' detector for light transmitted through the mirror
        ad ad_refl m1.p2.o 0  # `amplitude' detector for light reflected from the mirror
        """
        )

    def test_mirror_transmissivity(self):
        """Test sweeping a mirror's transmissivity"""
        kat = self.kat.deepcopy()

        kat.parse(
            """
        analysis xaxis &m1.T lin 0.5 0 100  # Sweep mirror transmissivity from 0.5 to 0 with 100 steps
        """
        )

        out = kat.run()
        xaxis = np.linspace(0.5, 0, 101)
        transmitted = 1j * xaxis ** 0.5
        reflected = np.ones(101) * 0.5 ** 0.5

        assert_allclose(out["ad_trans"], transmitted)
        assert_allclose(out["ad_refl"], reflected)

        kat = self.reverse_kat.deepcopy()

        kat.parse(
            """
        analysis xaxis &m1.T lin 0.5 0 100  # Sweep mirror transmissivity from 0.5 to 0 with 100 steps
        """
        )
        out = kat.run()
        assert_allclose(out["ad_trans"], transmitted)
        assert_allclose(out["ad_refl"], reflected)

    def test_mirror_reflectivity(self):
        """Test sweeping a mirror's reflectivity"""
        kat = self.kat.deepcopy()

        kat.parse(
            """
        analysis xaxis &m1.R lin 0.5 0 100  # Sweep mirror reflectivity from 0.5 to 0 with 100 steps
        """
        )

        out = kat.run()
        xaxis = np.linspace(0.5, 0, 101)
        reflected = xaxis ** 0.5
        transmitted = 1j * np.ones(101) * 0.5 ** 0.5

        assert_allclose(out["ad_trans"], transmitted)
        assert_allclose(out["ad_refl"], reflected)

        kat = self.reverse_kat.deepcopy()

        kat.parse(
            """
        analysis xaxis &m1.R lin 0.5 0 100  # Sweep mirror reflectivity from 0.5 to 0 with 100 steps
        """
        )
        out = kat.run()
        assert_allclose(out["ad_trans"], transmitted)
        assert_allclose(out["ad_refl"], reflected)

    @pytest.mark.xfail()
    def test_mirror_loss(self):
        """Test sweeping a mirror's loss"""
        # FIXME: This test will fail until
        kat = self.kat.deepcopy()

        kat.parse(
            """
        analysis xaxis &m1.L lin 0 1 100  # Sweep mirror loss from 0 to 1 with 100 steps
        """
        )

        out = kat.run()
        xaxis = np.linspace(0, 1, 101)
        reflected = (0.5 * (1 - xaxis)) ** 0.5
        transmitted = 1j * reflected

        assert_allclose(out["ad_trans"], transmitted)
        assert_allclose(out["ad_refl"], reflected)

        kat = self.reverse_kat.deepcopy()

        kat.parse(
            """
        analysis xaxis &m1.L lin 0 1 100  # Sweep mirror loss from 0 to 1 with 100 steps
        """
        )
        out = kat.run()
        assert_allclose(out["ad_trans"], transmitted)
        assert_allclose(out["ad_refl"], reflected)

    def test_mirror_tuning(self):
        """Test sweeping a mirror's tuning"""
        kat = self.kat.deepcopy()

        kat.parse(
            """
        analysis xaxis &m1.phi lin 0 180 100  # Sweep mirror tuning
        """
        )

        out = kat.run()
        reflected = 0.5 ** 0.5 * np.exp(2j * np.deg2rad(np.linspace(0, 180, 101)))
        transmitted = 1j * np.ones(101) * 0.5 ** 0.5

        assert_allclose(out["ad_trans"], transmitted)
        assert_allclose(out["ad_refl"], reflected)

        kat = self.reverse_kat.deepcopy()

        kat.parse(
            """
        analysis xaxis &m1.phi lin 0 180 100  # Sweep mirror tuning
        """
        )
        out = kat.run()
        assert_allclose(out["ad_trans"], transmitted)
        assert_allclose(out["ad_refl"], reflected.conjugate())
