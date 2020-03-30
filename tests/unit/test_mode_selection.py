# pylint: disable=no-member

from unittest import TestCase

import finesse


class ModeSelectionTestCase(TestCase):
    """Test cases for selecting modes to include in a model."""

    @classmethod
    def setUpClass(cls):
        cls.model = finesse.Model()

    def setUp(self):
        self.model.maxtem = "off"

    def test_maxtem_off(self):
        self.model.maxtem = "off"

        self.assertListEqual(self.model.homs.tolist(), [[0, 0]])
        self.assertIsNone(self.model.maxtem)

    def test_maxtem_zero(self):
        self.model.maxtem = 0

        self.assertListEqual(self.model.homs.tolist(), [[0, 0]])
        self.assertEqual(self.model.maxtem, 0)

    def test_maxtem_on(self):
        self.model.maxtem = 2

        homs = [[0, 0], [0, 1], [0, 2], [1, 0], [1, 1], [2, 0]]
        self.assertListEqual(self.model.homs.tolist(), homs)
        self.assertEqual(self.model.maxtem, 2)

    def test_maxtem_on_increased(self):
        self.model.maxtem = 1
        homs = [[0, 0], [0, 1], [1, 0]]
        self.assertListEqual(self.model.homs.tolist(), homs)
        self.assertEqual(self.model.maxtem, 1)

        self.model.maxtem = 2
        homs = [[0, 0], [0, 1], [0, 2], [1, 0], [1, 1], [2, 0]]
        self.assertListEqual(self.model.homs.tolist(), homs)
        self.assertEqual(self.model.maxtem, 2)

    def test_maxtem_on_decreased(self):
        self.model.maxtem = 2
        homs = [[0, 0], [0, 1], [0, 2], [1, 0], [1, 1], [2, 0]]
        self.assertListEqual(self.model.homs.tolist(), homs)
        self.assertEqual(self.model.maxtem, 2)

        self.model.maxtem = 1
        homs = [[0, 0], [0, 1], [1, 0]]
        self.assertListEqual(self.model.homs.tolist(), homs)
        self.assertEqual(self.model.maxtem, 1)

    def test_maxtem_on_to_off(self):
        self.model.maxtem = 1
        homs = [[0, 0], [0, 1], [1, 0]]
        self.assertListEqual(self.model.homs.tolist(), homs)
        self.assertEqual(self.model.maxtem, 1)

        self.model.maxtem = "off"
        self.assertListEqual(self.model.homs.tolist(), [[0, 0]])
        self.assertIsNone(self.model.maxtem)

    def test_even_modes_specify_maxtem(self):
        self.model.select_modes("even", 4)

        homs = [[0, 0], [0, 2], [0, 4], [2, 0], [2, 2], [4, 0]]
        self.assertListEqual(self.model.homs.tolist(), homs)
        self.assertEqual(self.model.maxtem, 4)

    def test_even_modes_model_maxtem(self):
        self.model.maxtem = 2
        self.model.homs = "even"

        homs = [[0, 0], [0, 2], [2, 0]]
        self.assertListEqual(self.model.homs.tolist(), homs)
        self.assertEqual(self.model.maxtem, 2)

    def test_odd_modes_specify_maxtem(self):
        self.model.select_modes("odd", 3)

        homs = [[0, 0], [0, 1], [0, 3], [1, 0], [1, 1], [3, 0]]
        self.assertListEqual(self.model.homs.tolist(), homs)
        self.assertEqual(self.model.maxtem, 3)

    def test_odd_modes_model_maxtem(self):
        self.model.maxtem = 2
        self.model.homs = "odd"

        homs = [[0, 0], [0, 1], [1, 0], [1, 1]]
        self.assertListEqual(self.model.homs.tolist(), homs)
        self.assertEqual(self.model.maxtem, 2)

    def test_tangential_modes_specify_maxtem(self):
        self.model.select_modes("x", 5)

        homs = [[0, 0], [1, 0], [2, 0], [3, 0], [4, 0], [5, 0]]
        self.assertListEqual(self.model.homs.tolist(), homs)
        self.assertEqual(self.model.maxtem, 5)

    def test_tangential_modes_model_maxtem(self):
        self.model.maxtem = 3
        self.model.select_modes("x")

        homs = [[0, 0], [1, 0], [2, 0], [3, 0]]
        self.assertListEqual(self.model.homs.tolist(), homs)
        self.assertEqual(self.model.maxtem, 3)

    def test_sagittal_modes_specify_maxtem(self):
        self.model.select_modes("y", 4)

        homs = [[0, 0], [0, 1], [0, 2], [0, 3], [0, 4]]
        self.assertListEqual(self.model.homs.tolist(), homs)
        self.assertEqual(self.model.maxtem, 4)

    def test_sagittal_modes_model_maxtem(self):
        self.model.maxtem = 3
        self.model.select_modes("y")

        homs = [[0, 0], [0, 1], [0, 2], [0, 3]]
        self.assertListEqual(self.model.homs.tolist(), homs)
        self.assertEqual(self.model.maxtem, 3)

    def test_insert_single_mode(self):
        self.model.maxtem = 3
        self.model.select_modes("x")
        self.model.include_modes("11")

        homs = [[0, 0], [1, 0], [1, 1], [2, 0], [3, 0]]
        self.assertListEqual(self.model.homs.tolist(), homs)
        self.assertEqual(self.model.maxtem, 3)

    def test_insert_multiple_modes(self):
        self.model.select_modes("even", 4)
        self.model.include_modes(["11", "32", "50"])

        homs = [[0, 0], [0, 2], [0, 4], [1, 1], [2, 0], [2, 2], [3, 2], [4, 0], [5, 0]]
        self.assertListEqual(self.model.homs.tolist(), homs)
        self.assertEqual(self.model.maxtem, 5)

    def test_negative_maxtem(self):
        with self.assertRaises(ValueError):
            self.model.maxtem = -1

        self.assertListEqual(self.model.homs.tolist(), [[0, 0]])
        self.assertIsNone(self.model.maxtem)

    def test_non_integer_maxtem(self):
        with self.assertRaises(ValueError):
            self.model.maxtem = 3.4

        self.assertListEqual(self.model.homs.tolist(), [[0, 0]])
        self.assertIsNone(self.model.maxtem)

    def test_unique_mode_indices(self):
        self.model.select_modes(["00", "11", "22", "11", "00"])

        homs = [[0, 0], [1, 1], [2, 2]]
        self.assertListEqual(self.model.homs.tolist(), homs)
        self.assertEqual(self.model.maxtem, 4)
