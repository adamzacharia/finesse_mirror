# pylint: disable=no-member

from unittest import TestCase

import finesse
import finesse.analysis as analysis
import finesse.components as components
import finesse.detectors as detectors


class MirrorReflectTransmitTestCase(TestCase):
    """Test cases for reflected and transmitted power from a single mirror."""

    @classmethod
    def setUpClass(cls):
        """Setting up the model in the OOP way."""
        cls.model = finesse.Model()

        cls.model.chain(
            components.Laser("L0"),
            components.Space("s0"),
            components.Mirror("M", R=0.5, T=0.5),
        )
        cls.model.add(detectors.PowerDetector("refl", cls.model.M.p1.o))
        cls.model.add(detectors.PowerDetector("trns", cls.model.M.p2.o))

    def test_fully_reflective(self):
        self.model.M.R = 1
        # TODO (sjr) remove this line when validators logic is implemented properly (Issue #34)
        self.model.M.T = 0

        self.assertEqual(self.model.M.T.value, 0)

        out = analysis.noxaxis(self.model)

        self.assertAlmostEqual(out["refl"], self.model.L0.P.value)
        self.assertEqual(out["trns"], 0)

    def test_fully_transmissive(self):
        self.model.M.T = 1
        # TODO (sjr) remove this line when validators logic is implemented properly (Issue #34)
        self.model.M.R = 0

        self.assertEqual(self.model.M.R.value, 0)

        out = analysis.noxaxis(self.model)

        self.assertAlmostEqual(out["trns"], self.model.L0.P.value)
        self.assertEqual(out["refl"], 0)

    def test_half_reflective(self):
        self.model.M.R = 0.5
        # TODO (sjr) remove this line when validators logic is implemented properly (Issue #34)
        self.model.M.T = 0.5

        self.assertAlmostEqual(self.model.M.T.value, 0.5)

        out = analysis.noxaxis(self.model)

        self.assertAlmostEqual(out["refl"], 0.5 * self.model.L0.P.value)
        self.assertAlmostEqual(out["trns"], 0.5 * self.model.L0.P.value)


class BeamsplitterReflectTransmitTestCase(TestCase):
    """Test cases for reflected and transmitted power from a single beam splitter."""

    @classmethod
    def setUpClass(cls):
        cls.model = finesse.Model()

        cls.model.chain(
            components.Laser("L0"),
            components.Space("s0"),
            components.Beamsplitter("BS", R=0.5, T=0.5),
        )
        cls.model.add(detectors.PowerDetector("refl", cls.model.BS.p2.o))
        cls.model.add(detectors.PowerDetector("trns", cls.model.BS.p3.o))

    def test_fully_reflective(self):
        self.model.BS.R = 1
        # TODO (sjr) remove this line when validators logic is implemented properly (Issue #34)
        self.model.BS.T = 0

        self.assertEqual(self.model.BS.T.value, 0)

        out = analysis.noxaxis(self.model)

        self.assertAlmostEqual(out["refl"], self.model.L0.P.value)
        self.assertEqual(out["trns"], 0)

    def test_fully_transmissive(self):
        self.model.BS.T = 1
        # TODO (sjr) remove this line when validators logic is implemented properly (Issue #34)
        self.model.BS.R = 0

        self.assertEqual(self.model.BS.R.value, 0)

        out = analysis.noxaxis(self.model)

        self.assertAlmostEqual(out["trns"], self.model.L0.P.value)
        self.assertEqual(out["refl"], 0)

    def test_half_reflective(self):
        self.model.BS.R = 0.5
        # TODO (sjr) remove this line when validators logic is implemented properly (Issue #34)
        self.model.BS.T = 0.5

        self.assertAlmostEqual(self.model.BS.T.value, 0.5)

        out = analysis.noxaxis(self.model)

        self.assertAlmostEqual(out["refl"], 0.5 * self.model.L0.P.value)
        self.assertAlmostEqual(out["trns"], 0.5 * self.model.L0.P.value)
