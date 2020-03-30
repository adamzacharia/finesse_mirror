# pylint: disable=no-member

from unittest import TestCase

import numpy as np

import finesse
import finesse.locks as locks


class MirrorReflectTransmitTestCase(TestCase):
    """Test cases for reflected and transmitted power from a single mirror."""

    @classmethod
    def setUpClass(cls):
        cls.ifo = finesse.build(
            """
        l L0 P=1
        s s0 L0.p1 M.p1
        m M R=0.5 T=0.5

        pd refl M.p1.o
        pd trns M.p2.o
        """
        )
        cls.model = cls.ifo.model

    def test_fully_reflective(self):
        self.model.M.R = 1
        # TODO (sjr) remove this line when validators logic is implemented properly (Issue #34)
        self.model.M.T = 0

        self.assertEqual(self.model.M.T.value, 0)

        out = self.ifo.run()

        self.assertAlmostEqual(out["refl"], self.model.L0.P.value)
        self.assertEqual(out["trns"], 0)

    def test_fully_transmissive(self):
        self.model.M.T = 1
        # TODO (sjr) remove this line when validators logic is implemented properly (Issue #34)
        self.model.M.R = 0

        self.assertEqual(self.model.M.R.value, 0)

        out = self.ifo.run()

        self.assertAlmostEqual(out["trns"], self.model.L0.P.value)
        self.assertEqual(out["refl"], 0)

    def test_half_reflective(self):
        self.model.M.R = 0.5
        # TODO (sjr) remove this line when validators logic is implemented properly (Issue #34)
        self.model.M.T = 0.5

        self.assertAlmostEqual(self.model.M.T.value, 0.5)

        out = self.ifo.run()

        self.assertAlmostEqual(out["refl"], 0.5 * self.model.L0.P.value)
        self.assertAlmostEqual(out["trns"], 0.5 * self.model.L0.P.value)


class BeamsplitterReflectTransmitTestCase(TestCase):
    """Test cases for reflected and transmitted power from a single beam splitter."""

    @classmethod
    def setUpClass(cls):
        cls.ifo = finesse.build(
            """
        l L0 P=1
        s s0 L0.p1 BS.p1
        bs BS R=0.5 T=0.5

        pd refl BS.p2.o
        pd trns BS.p3.o
        """
        )
        cls.model = cls.ifo.model

    def test_fully_reflective(self):
        self.model.BS.R = 1
        # TODO (sjr) remove this line when validators logic is implemented properly (Issue #34)
        self.model.BS.T = 0

        self.assertEqual(self.model.BS.T.value, 0)

        out = self.ifo.run()

        self.assertAlmostEqual(out["refl"], self.model.L0.P.value)
        self.assertEqual(out["trns"], 0)

    def test_fully_transmissive(self):
        self.model.BS.T = 1
        # TODO (sjr) remove this line when validators logic is implemented properly (Issue #34)
        self.model.BS.R = 0

        self.assertEqual(self.model.BS.R.value, 0)

        out = self.ifo.run()

        self.assertAlmostEqual(out["trns"], self.model.L0.P.value)
        self.assertEqual(out["refl"], 0)

    def test_half_reflective(self):
        self.model.BS.R = 0.5
        # TODO (sjr) remove this line when validators logic is implemented properly (Issue #34)
        self.model.BS.T = 0.5

        self.assertAlmostEqual(self.model.BS.T.value, 0.5)

        out = self.ifo.run()

        self.assertAlmostEqual(out["refl"], 0.5 * self.model.L0.P.value)
        self.assertAlmostEqual(out["trns"], 0.5 * self.model.L0.P.value)
