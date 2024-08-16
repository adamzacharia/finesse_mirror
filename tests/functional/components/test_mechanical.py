import pytest

from finesse import Model
from finesse.components import NodeType
from finesse.components.mechanical import get_mechanical_port


def test_get_mechanical_port():
    model = Model()
    model.parse(
        """
                l l1
                m m1 R=1 T=0
                """
    )
    with pytest.raises(TypeError):
        get_mechanical_port(model, "foo")
        get_mechanical_port(model.l1, "foo")
    assert get_mechanical_port(model.m1, "foo") == model.m1.mech
    model.m1._unfreeze()
    model.m1._add_port("mech2", NodeType.MECHANICAL)
    with pytest.raises(ValueError):
        get_mechanical_port(model.m1, "foo")
