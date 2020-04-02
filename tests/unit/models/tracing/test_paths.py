"""Model path tests."""

from finesse import Model
from finesse.components import Laser, Mirror
from ...fixtures import model


def test_path_lengths(model):
    """Test path lengths are the sum of the lengths of its spaces."""
    l1 = Laser("lsr")
    m1 = Mirror("m1")
    m2 = Mirror("m2")
    m3 = Mirror("m3")
    model.chain(l1, 0.5, m1, 3.25, m2, 10.5, m3)
    path = model.path(l1.p1.o, m3.p1.i)
    assert path.length == 14.25
