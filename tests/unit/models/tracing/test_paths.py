# pylint: disable=no-member

"""Model path tests."""

from finesse import Model
from finesse.components import Laser, Mirror


def test_optical_path_lengths(model):
    """Test path lengths are the sum of the lengths of its spaces."""
    l1 = Laser("lsr")
    m1 = Mirror("m1")
    m2 = Mirror("m2")
    m3 = Mirror("m3")
    model.chain(l1, 0.5, m1, 3.25, m2, 10.5, m3)
    path = model.path(l1.p1.o, m3.p1.i)
    assert path.length == 14.25


def test_optical_path_lengths__non_unity_nr(model):
    """Test path lengths account for index of refraction."""
    l1 = Laser("lsr")
    m1 = Mirror("m1")
    m2 = Mirror("m2")
    m3 = Mirror("m3")
    model.chain(l1, {"L": 3.0, "nr": 1.5}, m1, 3.25, m2, {"L": 10.5, "nr": 2}, m3)
    path = model.path(l1.p1.o, m3.p1.i)
    assert path.length == 10.5
