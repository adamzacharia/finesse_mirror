# pylint: disable=no-member

"""ABCD matrix result tests."""

from unittest import TestCase
import numpy as np

from finesse import Model
from finesse.components import Beamsplitter, Lens, Mirror, Nothing
from finesse.exceptions import NodeException

def abcd_space(L, nr):
    """Analytical form of ABCD matrix for a space."""
    return np.matrix(
        [
            [1.0, L/nr],
            [0.0, 1.0]
        ]
    )

def abcd_lens(f):
    """Analytical form of ABCD matrix for a lens."""
    return np.matrix(
        [
            [1.0, 0.0],
            [-1.0/f, 1.0]
        ]
    )

def abcd_mirror_t(nr1, nr2, rc):
    """Analytical form of ABCD matrix for transmission through a mirror."""
    return np.matrix(
        [
            [1.0, 0.0],
            [(nr2 - nr1)/rc, 1.0]
        ]
    )

def abcd_mirror_r(nr1, rc):
    """Analytical form of ABCD matrix for reflection from a mirror."""
    return np.matrix(
        [
            [1.0, 0.0],
            [-2*nr1/rc, 1.0]
        ]
    )

# TODO: separate this into separate file and call it ModelTestCase instead
#       as many of the other test cases require a resettable Model instance
class ABCDTestCase(TestCase):
    """Resettable test case for ABCD matrix tests."""
    def setUp(self):
        self.reset()

    def reset(self):
        """Reset model."""
        self.model = Model()


class SpaceABCDTestCase(ABCDTestCase):
    """Space component ABCD matrix tests."""
    def _construct_space(self, name, L, nr):
        self.model.add([Nothing("NULL1"), Nothing("NULL2")])
        self.model.connect(self.model.NULL1.n2, self.model.NULL2.n1, name=name, L=L, nr=nr)

    def test_space_abcd_refractive_index_unity_transmit(self):
        """Test space ABCD matrix for refractive index = 1."""
        # length = 1m, nr = 1.0
        L1 = 1.0
        nr = 1.0
        self._construct_space(name='S', L=L1, nr=nr)
        result = self.model.S.ABCD(self.model.NULL1.n2.o, self.model.NULL2.n1.i)
        target = abcd_space(L1, nr)
        self.assertListEqual(result.tolist(), target.tolist())
        # check that reversing propagation direction yields same result
        result_transmit_reversed = self.model.S.ABCD(self.model.NULL2.n1.o, self.model.NULL1.n2.i)
        self.assertListEqual(result_transmit_reversed.tolist(), target.tolist())

        # length = 34.5544 m, nr = 1.0
        L2 = 34.5544
        self.model.S.L = L2
        result_L2 = self.model.S.ABCD(self.model.NULL1.n2.o, self.model.NULL2.n1.i)
        target_L2 = abcd_space(L2, nr)
        self.assertListEqual(result_L2.tolist(), target_L2.tolist())

    def test_space_abcd_refractive_index_non_unity_transmit(self):
        """Test space ABCD matrix for refractive index != 1."""
        # length = 2m, nr = 1.44
        L = 2.0
        nr = 1.44
        self._construct_space(name='S', L=L, nr=nr)
        result = self.model.S.ABCD(self.model.NULL1.n2.o, self.model.NULL2.n1.i)
        target = abcd_space(L, nr)
        self.assertListEqual(result.tolist(), target.tolist())
        # check that reversing propagation direction yields same result
        result_transmit_reversed = self.model.S.ABCD(self.model.NULL2.n1.o, self.model.NULL1.n2.i)
        self.assertListEqual(result_transmit_reversed.tolist(), target.tolist())

    def test_space_abcd_reflect(self):
        """Test space ABCD matrix reflection."""
        self._construct_space(name='S', L=1.0, nr=1.0)
        self.assertRaises(
            NodeException,
            callable=self.model.S.ABCD,
            args=(self.model.NULL1.n2.o, self.model.NULL1.n2.i)
        )


class LensABCDTestCase(ABCDTestCase):
    """Lens component ABCD matrix tests."""
    def test_lens_abcd_transmit(self):
        """Test lens ABCD matrix on transmission."""
        # focal length = 11m
        f1 = 11.0
        lens = Lens("lens", f1)
        result = lens.ABCD(lens.n1.i, lens.n2.o)
        target = abcd_lens(f1)
        self.assertListEqual(result.tolist(), target.tolist())
        # check that reversing propagation direction yields same result
        result_transmit_reversed = lens.ABCD(lens.n2.i, lens.n1.o)
        self.assertListEqual(result_transmit_reversed.tolist(), target.tolist())

        # focal length = 34.5km
        f2 = 34.5e3
        lens.f = f2
        result_f2 = lens.ABCD(lens.n1.i, lens.n2.o)
        target_f2 = abcd_lens(f2)
        self.assertListEqual(result_f2.tolist(), target_f2.tolist())

    def test_lens_abcd_reflect(self):
        """Test lens ABCD matrix on reflection."""
        lens = Lens("lens", 1.0)
        self.assertRaises(
            NodeException,
            callable=lens.ABCD,
            args=(lens.n1.i, lens.n1.o)
        )


class MirrorABCDTestCase(ABCDTestCase):
    """Mirror component ABCD matrix tests."""
    def test_mirror_abcd_transmission_no_attached_spaces(self):
        """Test mirror ABCD matrix on transmission."""
        # radius of curvature = 2.5m, nr1 = nr2 = 1.0
        RoC = 2.5
        mirror = Mirror('M', Rc=RoC)
        result = mirror.ABCD(mirror.n1.i, mirror.n2.o)
        target = abcd_mirror_t(1.0, 1.0, RoC)
        self.assertListEqual(result.tolist(), target.tolist())

        # check reversed propagation
        result_transmit_reversed = mirror.ABCD(mirror.n2.i, mirror.n1.o)
        target_transmit_reversed = abcd_mirror_t(1.0, 1.0, -RoC)
        self.assertListEqual(result_transmit_reversed.tolist(), target_transmit_reversed.tolist())

    def test_mirror_abcd_reflection_no_attached_spaces(self):
        """Test mirror ABCD matrix on reflection."""
        # radius of curvature = 7.7m, nr1 = nr2 = 1.0
        RoC = 7.7
        mirror = Mirror('M', Rc=RoC)
        result = mirror.ABCD(mirror.n1.i, mirror.n1.o)
        target = abcd_mirror_r(1.0, RoC)
        self.assertListEqual(result.tolist(), target.tolist())

        # check reversed propagation
        result_refl_reversed = mirror.ABCD(mirror.n2.i, mirror.n2.o)
        target_refl_reversed = abcd_mirror_r(1.0, -RoC)
        self.assertListEqual(result_refl_reversed.tolist(), target_refl_reversed.tolist())
