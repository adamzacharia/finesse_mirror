"""Model path tests."""

from unittest import TestCase

from finesse import Model
from finesse.components import Laser, Mirror, Space


class PathTestCase(TestCase):
    """Path tests."""
    def setUp(self):
        self.reset()

    def reset(self):
        """Reset model."""
        self.model = Model()
        l1 = Laser('lsr')
        m1 = Mirror('m1')
        m2 = Mirror('m2')
        m3 = Mirror('m3')
        self.model.chain(l1, 0.5, m1, 3.25, m2, 10.5, m3)
        self.path = self.model.path(l1.p1.o, m3.p1.i)

    def test_path_lengths(self):
        """Test path lengths are the sum of the lengths of its spaces."""
        self.assertEqual(self.path.length, 14.25)

    def test_path_positions(self):
        """Test path component positions with respect to first."""
        positions = [disp for _, disp in self.path.positions]
        self.assertEqual(positions, [0, 0.5, 3.75, 14.25])

if __name__ == '__main__':
    import unittest
    unittest.main()
