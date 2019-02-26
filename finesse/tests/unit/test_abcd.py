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

def abcd_beamsplitter_t(nr1, nr2, alpha1, alpha2, rc):
    return np.matrix(
        [
            [np.cos(alpha2)/np.cos(alpha1), 0.0],
            [(nr2 - nr1)/rc, np.cos(alpha1)/np.cos(alpha2)]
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
        """Test mirror ABCD matrix on transmission with no attached spaces."""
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

        # radius of curvature = -12.6m, nr1 = nr2 = 1.0
        RoC = -12.6
        mirror.Rc = RoC
        result_neg_roc = mirror.ABCD(mirror.n1.i, mirror.n2.o)
        target_neg_roc = abcd_mirror_t(1.0, 1.0, RoC)
        self.assertListEqual(result_neg_roc.tolist(), target_neg_roc.tolist())

    def test_mirror_abcd_reflection_no_attached_spaces(self):
        """Test mirror ABCD matrix on reflection with no attached spaces."""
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

        # radius of curvature = -5.5m, nr1 = nr2 = 1.0
        RoC = -5.5
        mirror.Rc = RoC
        result_neg_roc = mirror.ABCD(mirror.n1.i, mirror.n1.o)
        target_neg_roc = abcd_mirror_r(1.0, RoC)
        self.assertListEqual(result_neg_roc.tolist(), target_neg_roc.tolist())

    def test_mirror_abcd_transmission_attached_space_nr_unity_at_port1(self):
        """Test mirror ABCD matrix on transmission with attached space (nr = 1) at first port."""
        # radius of curvature = 3.4m, nr1 = nr2 = 1.0
        RoC = 3.4
        self.model.chain(Nothing("NULL"), 1, Mirror("M", Rc=RoC))
        result = self.model.M.ABCD(self.model.M.n1.i, self.model.M.n2.o)
        target = abcd_mirror_t(1.0, 1.0, RoC)
        self.assertListEqual(result.tolist(), target.tolist())

    def test_mirror_abcd_transmission_attached_space_nr_nonunity_at_port1(self):
        """Test mirror ABCD matrix on transmission with attached space (nr != 1) at first port."""
        # radius of curvature = -37.99m, nr1 = 1.08, nr2 = 1.0
        RoC = -37.99
        nr1 = 1.08
        self.model.chain(Nothing("NULL"), {'L':1, "nr":nr1}, Mirror("M", Rc=RoC))
        result = self.model.M.ABCD(self.model.M.n1.i, self.model.M.n2.o)
        target = abcd_mirror_t(1.08, 1.0, RoC)
        self.assertListEqual(result.tolist(), target.tolist())

        # check reversed propagation
        result_trns_reversed = self.model.M.ABCD(self.model.M.n2.i, self.model.M.n1.o)
        target_trns_reversed = abcd_mirror_t(1.0, nr1, -RoC)
        self.assertListEqual(result_trns_reversed.tolist(), target_trns_reversed.tolist())

    def test_mirror_abcd_reflection_attached_space_nr_unity_at_port1(self):
        """Test mirror ABCD matrix on reflection with attached space (nr = 1) at first port."""
        # radius of curvature = 4.2m, nr1 = nr2 = 1.0
        RoC = 4.2
        self.model.chain(Nothing("NULL"), 1, Mirror("M", Rc=RoC))
        result = self.model.M.ABCD(self.model.M.n1.i, self.model.M.n1.o)
        target = abcd_mirror_r(1.0, RoC)
        self.assertListEqual(result.tolist(), target.tolist())

    def test_mirror_abcd_reflection_attached_space_nr_nonunity_at_port1(self):
        """Test mirror ABCD matrix on reflection with attached space (nr != 1) at first port."""
        # radius of curvature = -14.7m, nr1 = 1.3, nr2 = 1.0
        RoC = -14.7
        nr1 = 1.3
        self.model.chain(Nothing("NULL"), {'L':1, "nr":nr1}, Mirror("M", Rc=RoC))
        result = self.model.M.ABCD(self.model.M.n1.i, self.model.M.n1.o)
        target = abcd_mirror_r(nr1, RoC)
        self.assertListEqual(result.tolist(), target.tolist())

        # check reversed propagation
        result_refl_reversed = self.model.M.ABCD(self.model.M.n2.i, self.model.M.n2.o)
        target_refl_reversed = abcd_mirror_r(1.0, -RoC)
        self.assertListEqual(result_refl_reversed.tolist(), target_refl_reversed.tolist())

    def test_mirror_abcd_transmission_attached_spaces_nr_nonunity(self):
        """Test mirror ABCD matrix on transmission - attached spaces at both ports with (nr!=1)."""
        # radius of curvature = 17.67m, nr1 = 1.04, nr2 = 1.45
        RoC = 17.67
        nr1 = 1.04
        nr2 = 1.45
        self.model.chain(
            Nothing("NULL1"),
            {'L':1, "nr":nr1},
            Mirror("M", Rc=RoC),
            {'L':1, "nr":nr2},
            Nothing("NULL2")
        )
        result = self.model.M.ABCD(self.model.M.n1.i, self.model.M.n2.o)
        target = abcd_mirror_t(nr1, nr2, RoC)
        self.assertListEqual(result.tolist(), target.tolist())

        # check reversed propagation
        result_trns_reversed = self.model.M.ABCD(self.model.M.n2.i, self.model.M.n1.o)
        target_trns_reversed = abcd_mirror_t(nr2, nr1, -RoC)
        self.assertListEqual(result_trns_reversed.tolist(), target_trns_reversed.tolist())

    def test_mirror_abcd_reflection_attached_spaces_nr_nonunity(self):
        """Test mirror ABCD matrix on reflection - attached spaces at both ports with (nr!=1)."""
        # radius of curvature = -0.51m, nr1 = 1.11, nr2 = 1.55
        RoC = -0.51
        nr1 = 1.11
        nr2 = 1.55
        self.model.chain(
            Nothing("NULL1"),
            {'L':1, "nr":nr1},
            Mirror("M", Rc=RoC),
            {'L':1, "nr":nr2},
            Nothing("NULL2")
        )
        result = self.model.M.ABCD(self.model.M.n1.i, self.model.M.n1.o)
        target = abcd_mirror_r(nr1, RoC)
        self.assertListEqual(result.tolist(), target.tolist())

        # check reversed propagation
        result_refl_reversed = self.model.M.ABCD(self.model.M.n2.i, self.model.M.n2.o)
        target_refl_reversed = abcd_mirror_r(nr2, -RoC)
        self.assertListEqual(result_refl_reversed.tolist(), target_refl_reversed.tolist())


class BeamsplitterABCDTestCase(ABCDTestCase):
    """Beam splitter component ABCD matrix tests."""
    def test_bs_abcd_transmission_tangential_no_attached_spaces(self):
        """Test beam splitter ABCD matrix on transmission for the tangential plane
        with no attached spaces."""
        # radius of curvature = 2.5m, nr1 = nr2 = 1.0
        RoC = 2.5
        bs = Beamsplitter("BS", Rc=RoC)
        result = bs.ABCD(bs.n1.i, bs.n3.o)
        target = abcd_beamsplitter_t(1.0, 1.0, 0.0, 0.0, RoC)
        self.assertListEqual(result.tolist(), target.tolist())
