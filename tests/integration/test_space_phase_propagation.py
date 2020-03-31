# pylint: disable=no-member

from __future__ import division

from unittest import TestCase

import numpy as np
from numpy.testing import assert_allclose


import finesse
import finesse.analysis as analysis
import finesse.constants as constants
import finesse.components as components
import finesse.detectors as detectors


class SpacePhasePropagationTestCase(TestCase):
    """Tests for the phase of the light field as propagated over a space."""

    @classmethod
    def setUpClass(cls):
        """Setting up the model in the OOP way."""
        cls.model = finesse.Model()

        cls.model.chain(
            components.Laser("L0"),
            components.Space("s0"),
            components.Mirror("M", R=1, T=0),
        )
        cls.model.add(
            detectors.AmplitudeDetector("ad_lsr", cls.model.L0.p1.o, cls.model.L0.f.ref)
        )
        cls.model.add(
            detectors.AmplitudeDetector("ad_in", cls.model.M.p1.i, cls.model.L0.f.ref)
        )
        cls.model.add(
            detectors.AmplitudeDetector("ad_refl", cls.model.M.p1.o, cls.model.L0.f.ref)
        )
        cls.model.add(
            detectors.AmplitudeDetector(
                "ad_back", cls.model.L0.p1.i, cls.model.L0.f.ref
            )
        )

    def test_carrier_propagation(self):
        out = analysis.noxaxis(self.model)

        self.assertEqual(out["ad_lsr"], out["ad_in"])
        self.assertEqual(out["ad_lsr"], out["ad_refl"])
        self.assertEqual(out["ad_lsr"], out["ad_back"])

    def test_freq_offset_propagation(self):
        freqs = np.linspace(-1e3, 1e3, 100)

        out = analysis.xaxis(self.model.L0.f, freqs[0], freqs[-1], freqs.size - 1)

        # assert that field at L0.p1.o doesn't change
        zeros = np.zeros(freqs.size - 1, dtype=np.complex128)
        assert_allclose(np.diff(out["ad_lsr"]), zeros)

        s0_L = self.model.elements["s0"].L.value
        s0_n = self.model.elements["s0"].nr.value
        # test that the field propagation across the space (towards mirror M) is
        # equal to expected analytic result
        prop = np.exp(-1j * 2 * np.pi * freqs * s0_L * s0_n / constants.C_LIGHT)
        assert_allclose(out["ad_in"], prop)

        # and test that the field propagation across the space in the
        # other direction (back towards laser L0) is equal to just another
        # factor of the propagation term from above
        assert_allclose(out["ad_back"], prop ** 2)
